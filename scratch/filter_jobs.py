import os
import requests
import json
import re

token = None
with open('.env') as f:
    for line in f:
        line = line.strip()
        if line.startswith('APIFY_API_TOKEN='):
            token = line.split('=', 1)[1].strip().strip('\"\'')

datasets = ['pmCU1R3nkKYBeZGh0', 'Wq2rP8GY427Lys8TQ', 'oN1FgJZDfeK85UAjd', 'JIdibT1Q35sZmahXf', '3Cgcs2M5uxLWzRKHS']

all_jobs = []
for ds in datasets:
    try:
        url = f'https://api.apify.com/v2/datasets/{ds}/items?token={token}'
        r = requests.get(url, timeout=30)
        items = r.json()
        print(f'Fetched {len(items)} items from {ds}', flush=True)
        all_jobs.extend(items)
    except Exception as e:
        print(f'Error fetching {ds}: {e}', flush=True)

# Add Himalayas
try:
    him = requests.get('https://himalayas.app/jobs/api?search=flutter', timeout=15).json().get('jobs', [])
    print(f'Fetched {len(him)} from Himalayas', flush=True)
    for h in him:
        all_jobs.append({
            'title': h.get('title'),
            'companyName': h.get('companyName') or (h.get('company', {}).get('name') if isinstance(h.get('company'), dict) else str(h.get('company'))),
            'location': 'Worldwide' if h.get('worldwide') else str(h.get('locationRestrictions', '')),
            'descriptionText': (h.get('description', '') or h.get('excerpt', '')) + ' ' + (h.get('seniority', '') or ''),
            'link': h.get('applicationUrl') or h.get('url'),
            'applyUrl': h.get('applicationUrl') or h.get('url'),
            'source': 'Himalayas'
        })
except Exception as e:
    print('Himalayas err:', e, flush=True)

# Add Jobicy
try:
    jobi = requests.get('https://jobicy.com/api/v2/remote-jobs?count=50&tag=flutter', timeout=15).json().get('jobs', [])
    print(f'Fetched {len(jobi)} from Jobicy', flush=True)
    for j in jobi:
        all_jobs.append({
            'title': j.get('jobTitle'),
            'companyName': j.get('companyName'),
            'location': j.get('jobGeo'),
            'descriptionText': (j.get('jobExcerpt', '') or '') + ' ' + (j.get('jobDescription', '') or ''),
            'link': j.get('url'),
            'applyUrl': j.get('url'),
            'source': 'Jobicy'
        })
except Exception as e:
    print('Jobicy err:', e, flush=True)

# Add Remotive
try:
    rem = requests.get('https://remotive.com/api/remote-jobs?search=flutter', timeout=15).json().get('jobs', [])
    print(f'Fetched {len(rem)} from Remotive', flush=True)
    for rm in rem:
        all_jobs.append({
            'title': rm.get('title'),
            'companyName': rm.get('company_name'),
            'location': rm.get('candidate_required_location'),
            'descriptionText': rm.get('description', ''),
            'link': rm.get('url'),
            'applyUrl': rm.get('url'),
            'source': 'Remotive'
        })
except Exception as e:
    print('Remotive err:', e, flush=True)

print(f'Total aggregated raw jobs: {len(all_jobs)}', flush=True)

# Strict Anti-Riba / Anti-Banking / Anti-Pinjol / Anti-Insurance
RIBA_KEYWORDS = [
    'bank', 'banking', 'lending', 'loan', 'loans', 'pinjol', 'credit card', 'credit repair', 
    'credit score', 'insurance', 'asuransi', 'underwriter', 'underwriting', 'gambling', 'betting', 'casino', 
    'poker', 'fanduel', 'kikoff', 'geico', 'moniepoint', 'allianz', 'prudential', 'axa', 
    'mortgage', 'payday', 'usury'
]

# Strict Geo & Citizenship Restrictions
RESTRICTED_GEO_KEYWORDS = [
    'u.s. citizen', 'us citizen', 'green card', 'w2 only', 'w-2 only', 'must reside in the united states',
    'must reside in the us', 'must reside in us', 'must be based in the us', 'must be located in the us',
    'us only', 'usa only', 'authorized to work in the us', 'sponsorship is not available', 
    'right to work in the uk', 'must reside in the uk', 'uk only', 'must be based in brazil',
    'latam only', 'latin america only', 'must reside in canada', 'canada only', 'hybrid', 'on-site',
    'onsite', 'security clearance', 'secret clearance', 'department of defense', 'in-office',
    'filipino citizen', 'philippine citizen', 'right to work in germany', 'right to work in spain',
    'eu only', 'european union only', 'must reside in europe', 'schengen', 'relocation'
]

seen_links = set()
seen_keys = set()
valid_jobs = []

for it in all_jobs:
    title = (it.get('title') or it.get('jobTitle') or '').strip()
    company = (it.get('companyName') or it.get('company') or '').strip()
    loc = (it.get('location') or it.get('jobGeo') or '').strip()
    desc = (it.get('descriptionText') or it.get('description') or it.get('descriptionHtml') or '').strip()
    link = it.get('applyUrl') or it.get('link') or it.get('url') or ''
    
    if not title or not company or not link:
        continue
    
    # Must be Flutter or Mobile
    has_flutter = 'flutter' in title.lower() or ('mobile' in title.lower() and 'flutter' in desc.lower())
    if not has_flutter:
        continue
    
    # Exclude non-dev
    is_dev = any(w in title.lower() for w in ['engineer', 'developer', 'desenvolvedor', 'programador', 'lead', 'architect', 'mobile', 'fullstack', 'full stack'])
    if not is_dev:
        continue
    
    # 1. Anti-Riba Check
    is_riba = False
    for rk in RIBA_KEYWORDS:
        if rk in title.lower() or rk in company.lower():
            is_riba = True
            break
        # If in description, check if core business is banking/lending/insurance
        if re.search(r'\b' + re.escape(rk) + r'\b', desc.lower()):
            if any(term in desc.lower() for term in ['credit product', 'interest-bearing', 'loan origination', 'insurance policy', 'banking license', 'personal loan', 'financial lending']):
                is_riba = True
                break
    if is_riba:
        continue
        
    # 2. Geo / Visa check
    is_restricted = False
    for gk in RESTRICTED_GEO_KEYWORDS:
        if gk in desc.lower() or gk in loc.lower():
            is_restricted = True
            break
    if is_restricted:
        continue
    
    # Deduplicate
    key = f"{title.lower()}_{company.lower()}"
    if link in seen_links or key in seen_keys:
        continue
    seen_links.add(link)
    seen_keys.add(key)
    
    valid_jobs.append({
        'title': title,
        'company': company,
        'location': loc or 'Remote (Worldwide)',
        'link': link,
        'snippet': ' '.join(desc[:250].split())
    })

print(f'\n=== STRICTLY MATCHING, HALAL, GLOBALLY REMOTE JOBS: {len(valid_jobs)} ===', flush=True)
for idx, j in enumerate(valid_jobs, 1):
    print(f"{idx}. {j['title']} at {j['company']} ({j['location']})")
    print(f"   Link: {j['link']}")
    print(f"   Desc: {j['snippet'][:150]}...")

with open('Remote_Jobs/filtered_jobs.json', 'w') as f:
    json.dump(valid_jobs, f, indent=2)
