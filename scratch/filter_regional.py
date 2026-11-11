import requests
import json
import re

token = None
with open('.env') as f:
    for line in f:
        line = line.strip()
        if line.startswith('APIFY_API_TOKEN='):
            token = line.split('=', 1)[1].strip().strip('\"\'')

url = f'https://api.apify.com/v2/datasets/eg7fX4TGIzT01zIt1/items?token={token}'
items = requests.get(url).json()
print(f'Total items fetched: {len(items)}')

# Riba / Lending / Bank / Insurance Keywords
RIBA_KEYWORDS = [
    'bank', 'banking', 'lending', 'loan', 'loans', 'pinjol', 'credit card', 'credit repair', 
    'credit score', 'insurance', 'asuransi', 'underwriter', 'underwriting', 'gambling', 'betting', 'casino', 
    'poker', 'mortgage', 'payday', 'usury', 'dbs', 'ocbc', 'uob', 'maybank', 'cimb', 'anz', 'nab', 'westpac',
    'commonwealth bank', 'aia', 'prudential', 'great eastern'
]

# Restrictions: local visa / on-site / citizenship / Japanese language required
RESTRICTED_KEYWORDS = [
    'must be a citizen of', 'citizen only', 'pr only', 'permanent resident only',
    'citizens or permanent residents only', 'australian citizen', 'singaporean citizen',
    'malaysian citizen', 'japanese native', 'jlpt n1', 'jlpt n2', 'jlpt n3',
    'fluent japanese required', 'native japanese', 'business japanese required',
    'must reside in singapore', 'must reside in australia', 'must reside in malaysia',
    'must reside in japan', 'hybrid', 'on-site', 'onsite', 'in-office', 'relocation required',
    'must be located in singapore', 'must be located in australia', 'must be based in australia'
]

valid_jobs = []
seen = set()

for it in items:
    title = (it.get('title') or '').strip()
    company = (it.get('companyName') or '').strip()
    loc = (it.get('location') or '').strip()
    desc = (it.get('descriptionText') or it.get('description') or '').strip()
    link = it.get('applyUrl') or it.get('link') or ''
    
    if not title or not company or not link:
        continue
        
    full_text = f'{title} {company} {loc} {desc}'.lower()
    
    # Must be Flutter / Mobile
    if 'flutter' not in full_text:
        continue
    is_dev = any(w in title.lower() for w in ['engineer', 'developer', 'lead', 'architect', 'mobile', 'fullstack', 'full stack'])
    if not is_dev:
        continue
        
    # Check Riba
    is_riba = False
    for rk in RIBA_KEYWORDS:
        if rk in title.lower() or rk in company.lower():
            is_riba = True
            break
        if re.search(r'\b' + re.escape(rk) + r'\b', desc.lower()):
            if any(term in desc.lower() for term in ['credit product', 'interest-bearing', 'loan origination', 'insurance policy', 'banking license', 'personal loan', 'financial lending']):
                is_riba = True
                break
    if is_riba:
        continue
        
    # Check Restricted keywords
    is_restricted = False
    for rk in RESTRICTED_KEYWORDS:
        if rk in full_text:
            is_restricted = True
            break
    if is_restricted:
        continue
        
    # Deduplicate
    key = f'{title.lower()}_{company.lower()}'
    if key in seen or link in seen:
        continue
    seen.add(key)
    seen.add(link)
    
    valid_jobs.append({
        'title': title,
        'company': company,
        'location': loc,
        'link': link,
        'description': desc[:300].replace('\n', ' ')
    })

print(f'\nTotal matching target region jobs: {len(valid_jobs)}')
for idx, j in enumerate(valid_jobs, 1):
    print(f"{idx}. {j['title']} at {j['company']} ({j['location']})")
    print(f"   Link: {j['link']}")
    print(f"   Snippet: {j['description'][:140]}...")

with open('Remote_Jobs/regional_remote_jobs.json', 'w') as f:
    json.dump(valid_jobs, f, indent=2)
