"""
Step 2: Extract entities and relations using LLM
"""

import json
import os
from typing import List, Dict
import re
import time
from openai import OpenAI

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv is not None:
    current_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(current_dir)
    load_dotenv(os.path.join(project_root, ".env"))
    load_dotenv(os.path.join(current_dir, ".env"))

# Initialize OpenAI client
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


COMPANY_ALIASES = {
    "Apple Inc.": ["Apple", "Apple Inc.", "Apple Computer"],
    "Amazon (company)": ["Amazon", "Amazon.com", "Amazon.com, Inc."],
    "Meta Platforms": ["Meta", "Meta Platforms", "Facebook"],
    "Google": ["Google", "Alphabet Inc.", "Alphabet"],
    "Microsoft": ["Microsoft", "Microsoft Corporation"],
    "IBM": ["IBM", "International Business Machines"],
    "Intel": ["Intel", "Intel Corporation"],
    "Nvidia": ["Nvidia", "NVIDIA"],
    "Tesla, Inc.": ["Tesla", "Tesla, Inc.", "Tesla Motors"],
    "Adobe Inc.": ["Adobe", "Adobe Inc.", "Adobe Systems"],
    "Oracle Corporation": ["Oracle", "Oracle Corporation"],
    "Samsung Electronics": ["Samsung", "Samsung Electronics"],
}


def split_names(raw_names: str) -> List[str]:
    cleaned = re.sub(r"\[[^\]]+\]", "", raw_names)
    cleaned = re.sub(r"\([^)]*\)", "", cleaned)
    cleaned = re.split(r"\b(?:to|who|which|while|after|before|during|with)\b", cleaned, maxsplit=1)[0]
    cleaned = cleaned.replace(" and ", ",")
    parts = [part.strip(" .,") for part in cleaned.split(",")]
    names = []
    for part in parts:
        if len(part) > 60:
            continue
        if len(part.split()) >= 2 and not re.search(r"\d", part):
            names.append(part)
    return names[:5]


def normalize_text_for_extraction(text: str) -> str:
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = re.sub(r"(?<=[A-Za-z])(?=\d)", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def canonical_company_name(title: str) -> str:
    return title.strip()


def find_known_companies(text: str, current_company: str, all_companies: List[str]) -> List[str]:
    found = []
    for company in all_companies:
        if company == current_company:
            continue
        aliases = COMPANY_ALIASES.get(company, [company])
        if any(alias and alias in text for alias in aliases):
            found.append(company)
    return found


def extract_company_summary(text: str) -> str:
    first_paragraph = text.split("\n", 1)[0].strip()
    sentences = re.split(r"(?<=[.!?])\s+", first_paragraph)
    return " ".join(sentences[:2]).strip()[:500]


def extract_founded_year(text: str) -> str | None:
    match = re.search(r"founded(?: in)?\s+(?:on\s+[^,]+,\s+)?(\d{4})", text, re.IGNORECASE)
    return match.group(1) if match else None


def add_relation(relations: List[Dict], subject: str, relation: str, obj: str, source: str):
    if subject and relation and obj:
        relations.append({
            "subject": subject.strip(),
            "relation": relation.strip(),
            "object": obj.strip(),
            "source": source,
        })


def build_offline_extraction(text: str, company_name: str, all_companies: List[str]) -> Dict:
    normalized_text = normalize_text_for_extraction(text)
    entities = [{"name": company_name, "type": "company"}]
    relations = []
    seen_entities = {company_name.lower()}

    summary = extract_company_summary(normalized_text)
    founded_year = extract_founded_year(normalized_text)
    if founded_year:
        entities.append({"name": founded_year, "type": "event"})
        add_relation(relations, company_name, "founded_in", founded_year, company_name)
        seen_entities.add(founded_year.lower())

    founder_patterns = [
        r"founded in \d{4} by([^\.]+)",
        r"was founded by([^\.]+)",
        r"founded by([^\.]+)",
        r"co-founded[^\.]*(?:by)?([^\.]+)",
    ]
    for pattern in founder_patterns:
        match = re.search(pattern, normalized_text, re.IGNORECASE)
        if match:
            for name in split_names(match.group(1)):
                if name.lower() not in seen_entities:
                    entities.append({"name": name, "type": "person"})
                    seen_entities.add(name.lower())
                add_relation(relations, company_name, "founded_by", name, company_name)
            break

    summary_patterns = [
        (r"focused on([^\.]+)", "focuses_on", "technology"),
        (r"engaged in([^\.]+)", "operates_in", "technology"),
        (r"provides software for([^\.]+)", "provides", "technology"),
        (r"best-known software products are([^\.]+)", "develops", "product"),
        (r"product lineup includes([^\.]+)", "produces", "product"),
        (r"products include([^\.]+)", "produces", "product"),
        (r"subsidiaries, including([^\.]+)", "owns", "company"),
        (r"owns and operates([^\.]+)", "owns", "company"),
    ]

    for pattern, relation_type, entity_type in summary_patterns:
        match = re.search(pattern, normalized_text, re.IGNORECASE)
        if not match:
            continue
        candidates = split_names(match.group(1).replace(" as ", ",").replace(" such as ", ","))
        if not candidates:
            candidates = [part.strip(" .,") for part in re.split(r",|;", match.group(1))[:8]]
        for candidate in candidates:
            if len(candidate) < 2:
                continue
            if candidate.lower() not in seen_entities:
                entities.append({"name": candidate, "type": entity_type})
                seen_entities.add(candidate.lower())
            add_relation(relations, company_name, relation_type, candidate, company_name)

    parent_match = re.search(r"parent company\s+([A-Z][A-Za-z0-9&.,\- ]+)", normalized_text, re.IGNORECASE)
    if parent_match:
        parent_name = parent_match.group(1).strip(" .,;")
        if parent_name.lower() not in seen_entities:
            entities.append({"name": parent_name, "type": "company"})
            seen_entities.add(parent_name.lower())
        add_relation(relations, company_name, "parent_company", parent_name, company_name)

    acquired_match = re.findall(r"acquir(?:ed|ing)\s+([A-Z][A-Za-z0-9&.,\- ]+)", normalized_text)
    for acquired in acquired_match[:5]:
        acquired_name = acquired.strip(" .,;")
        if len(acquired_name) > 60:
            continue
        if acquired_name.lower() not in seen_entities:
            entities.append({"name": acquired_name, "type": "company"})
            seen_entities.add(acquired_name.lower())
        add_relation(relations, company_name, "acquired", acquired_name, company_name)

    for related_company in find_known_companies(normalized_text, company_name, all_companies)[:8]:
        if related_company.lower() not in seen_entities:
            entities.append({"name": related_company, "type": "company"})
            seen_entities.add(related_company.lower())
        add_relation(relations, company_name, "related_to", related_company, company_name)

    return {
        "entities": entities,
        "relations": relations,
        "summary": summary,
    }

def extract_entities_and_relations(text: str, company_name: str) -> Dict:
    """
    Use LLM to extract entities and relations from text.
    Returns entities and relations as triples: (entity1, relation, entity2)
    """
    
    prompt = f"""Extract entities and relationships from the following text about {company_name}.

Return the response as a JSON object with this structure:
{{
    "entities": [
        {{"name": "entity name", "type": "company|person|technology|product|event"}},
        ...
    ],
    "relations": [
        {{"subject": "entity1", "relation": "relationship type", "object": "entity2"}},
        ...
    ]
}}

Focus on:
- Company entities (subsidiaries, competitors, partners)
- Key people (founders, CEOs, executives)
- Technologies and products
- Important events and founding information
- Business relationships and acquisitions

Text:
{text[:3000]}  # Limit to first 3000 chars to control costs

Return ONLY valid JSON, no other text."""

    if client is None:
        raise RuntimeError("OpenAI client is not configured")

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an expert at extracting entities and relationships from business text."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1000,
            timeout=30
        )
        
        response_text = response.choices[0].message.content
        
        # Try to parse JSON
        try:
            data = json.loads(response_text)
            return data
        except json.JSONDecodeError:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return data
            else:
                print(f"Could not parse JSON for {company_name}")
                return {"entities": [], "relations": []}
    
    except Exception as e:
        print(f"Error extracting from {company_name}: {e}")
        return {"entities": [], "relations": []}

def extract_from_all_companies(companies_data: List[Dict], output_path: str = "data/extracted_graph.json") -> Dict:
    """Extract entities and relations from all companies"""
    
    print(f"\nExtracting entities and relations from {len(companies_data)} companies...")
    
    all_entities = set()
    all_relations = []
    entity_to_type = {}
    company_summaries = {}
    all_company_names = [canonical_company_name(company["title"]) for company in companies_data]
    
    for i, company in enumerate(companies_data, 1):
        print(f"[{i}/{len(companies_data)}] Processing {company['title']}...")
        
        company_title = canonical_company_name(company['title'])

        try:
            extraction = extract_entities_and_relations(company['content'], company_title)
        except Exception:
            extraction = {"entities": [], "relations": []}

        if not extraction.get('entities') and not extraction.get('relations'):
            extraction = build_offline_extraction(company['content'], company_title, all_company_names)

        company_summaries[company_title] = extraction.get('summary') or extract_company_summary(company['content'])
        
        # Collect entities
        if extraction.get('entities'):
            for entity in extraction['entities']:
                entity_name = entity.get('name', '').strip()
                entity_type = entity.get('type', 'unknown')
                if entity_name:
                    all_entities.add(entity_name)
                    entity_to_type[entity_name] = entity_type
        
        # Collect relations
        if extraction.get('relations'):
            for relation in extraction['relations']:
                subject = relation.get('subject', '').strip()
                rel_type = relation.get('relation', '').strip()
                obj = relation.get('object', '').strip()
                if subject and rel_type and obj:
                    all_relations.append({
                        'subject': subject,
                        'relation': rel_type,
                        'object': obj,
                        'source': company['title']
                    })
        
        # Rate limiting to avoid API issues
        time.sleep(1)
    
    # Deduplicate and clean relations
    unique_relations = []
    seen_relations = set()
    
    for rel in all_relations:
        rel_key = (rel['subject'].lower(), rel['relation'].lower(), rel['object'].lower())
        if rel_key not in seen_relations:
            unique_relations.append(rel)
            seen_relations.add(rel_key)
    
    graph_data = {
        'entities': [
            {'name': entity, 'type': entity_to_type.get(entity, 'unknown')} 
            for entity in sorted(all_entities)
        ],
        'relations': unique_relations,
        'company_summaries': company_summaries,
        'summary': {
            'total_entities': len(all_entities),
            'total_relations': len(unique_relations),
            'sources': len(companies_data)
        }
    }
    
    # Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(graph_data, f, ensure_ascii=False, indent=2)
    
    print(f"✓ Extracted {len(all_entities)} entities and {len(unique_relations)} relations")
    print(f"  Saved to {output_path}")
    
    return graph_data

def main():
    """Main extraction function"""
    print("=" * 60)
    print("STEP 2: EXTRACT ENTITIES AND RELATIONS")
    print("=" * 60)
    
    # Load scraped data
    if not os.path.exists("data/raw_companies.json"):
        print("Error: Please run step 1 first (scrape_data.py)")
        return None
    
    with open("data/raw_companies.json", 'r', encoding='utf-8') as f:
        companies_data = json.load(f)
    
    regenerate = True
    if os.path.exists("data/extracted_graph.json"):
        with open("data/extracted_graph.json", 'r', encoding='utf-8') as f:
            graph_data = json.load(f)
        regenerate = graph_data.get('summary', {}).get('sources') != len(companies_data)
        if regenerate:
            print("Existing extraction does not match current corpus. Regenerating graph...")
        else:
            print("Extraction already exists. Loading from file...")

    if regenerate:
        graph_data = extract_from_all_companies(companies_data)
    
    # Print summary
    print("\nGraph Summary:")
    print(f"- Entities: {graph_data['summary']['total_entities']}")
    print(f"- Relations: {graph_data['summary']['total_relations']}")
    print(f"\nSample entities:")
    for entity in graph_data['entities'][:5]:
        print(f"  • {entity['name']} ({entity['type']})")
    
    print(f"\nSample relations:")
    for rel in graph_data['relations'][:5]:
        print(f"  • {rel['subject']} --[{rel['relation']}]--> {rel['object']}")
    
    return graph_data

if __name__ == "__main__":
    main()
