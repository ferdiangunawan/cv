---
name: remote-job-search
description: Find and scrape remote Flutter, mobile, and fullstack vacancies, verify whether an Indonesia-based candidate can apply, and rank them against the current CVs. Use for job searches, Walturn-like employers, and refreshing remote-job shortlists.
---

# Remote job search

Find jobs the candidate can realistically pursue from Indonesia. Deliver a sourced shortlist with explicit eligibility, freshness, pay evidence, CV fit, and unresolved questions.

## Establish the search

Read [candidate preferences](references/candidate-preferences.md), the current request, and the relevant CV sources. Current instructions override saved defaults. Do not ask again for a known salary floor or timezone preference. Ask only for missing information that materially changes the search, while continuing independent research.

Keep these separate:

- Where the person may physically work, which countries the employer can engage, and required working hours.
- Overall software experience and years using each technology.
- Published compensation, candidate expectations, agency client fees, and inferred affordability.
- A currently accessible advertisement, a confirmed hiring process, and a submitted application.

## Discover candidates

Use available web search and employer career pages. Use Apify when requested or when an authorized bounded scrape would improve coverage; see [scraping instructions](references/scraping.md). Credentials are not authorization for a paid run. Continue with public web research if Apify is unavailable or spending is not authorized.

Search several complementary groups rather than trusting a single board:

- Senior Flutter / mobile roles with Indonesia, ASEAN, APAC, worldwide, or work-from-anywhere wording.
- Flutter plus Node.js, Laravel, or backend ownership; Next.js/fullstack only when within the requested scope.
- International product studios, software agencies, and small product companies with distributed teams, as in the Walturn example.
- Employer-hosted ATS pages and employer-posted LinkedIn, Wellfound, or JOIN listings.

Example queries to adapt:

```text
"senior Flutter" "remote" "Indonesia"
"Flutter" "remote" "worldwide" careers
"Flutter" "remote" "ASEAN"
"Flutter Node.js" "remote" engineer
"Flutter developer" "remote" "$1,500"
```

Search by region and remote eligibility as well as pay. Do not filter out all undisclosed salaries or assume they meet the floor. A modest salary expectation may make a candidate commercially attractive, but does not establish an employer's motivation, hiring probability, or preference for a nationality.

Use a recent search window initially, then check older employer listings if they still offer a plausible application route. Deduplicate syndicated jobs by employer, role, employer job ID, and canonical application URL; preserve separate openings when their IDs or scopes differ. Strip tracking parameters without removing an ATS job identifier. Raw scrape counts are not counts of suitable vacancies.

## Verify each promising role

Open the employer's job detail and application destination when accessible. Prefer these over aggregator labels or search snippets. Record the check date, source URL, and a short supporting excerpt or paraphrase for each decision.

| Check | Decision rule |
| --- | --- |
| Availability | Record whether the source presents an open role, closed role, ongoing talent pool, conflicting dates/status, or inaccessible application. A recent crawl or repost does not establish a new vacancy. |
| Indonesia eligibility | Explicit Indonesia, an applicable regional country list, or worldwide eligibility supports inclusion. A generic remote badge or foreign city alone does not. |
| Location versus schedule | Being willing to work US hours does not satisfy US residency/work authorization or a requirement to live within CET +/-3 hours. Clarify whether timezone wording describes residence or overlap. |
| Attendance | Flag mandatory office visits, relocation, or recurring travel. Separate optional meetups from required attendance. |
| Pay | Preserve currency, period, gross/net basis, contract type, and source. Normalize only with stated assumptions. Agency billing rates are not worker salaries. |
| Skills and qualifications | Match production examples in the current CV; flag mandatory degree, language, native-platform, seniority, or backend requirements that the CV does not establish. |
| Project suitability | Apply current sector exclusions. For agencies, establish the actual assignment instead of treating the agency's entire client list as the job. |

If the page says Active but has an old deadline, mark availability uncertain. An Apply button or working form is evidence of an application route, not proof of an unfilled position. Follow the actual application page when it contradicts a search snippet. Do not repeatedly scrape a blocked site or bypass a login/CAPTCHA; report the verification gap and use another public source.

Use three groups: **apply now** for eligible listings presenting current recruitment, **confirm first** for material unknowns or contradictions, and **watchlist** for talent pools or closed roles at relevant companies. Even apply-now entries retain a note that hiring status is based on the page checked. Unknown pay must remain visible in any group. Never present a clearly closed role as an active recommendation to fill a quota.

## Rank and save

Rank by confirmed location eligibility, credible recruitment evidence, relevant production experience, role scope, and compensation evidence. Prefer a short list of strong matches over a large list of generic remote labels. Give a plain-language recommendation rather than invented ATS scores or hiring probabilities.

For each shortlisted job, include:

- Company, role, direct job/application links, date checked, and availability classification.
- Indonesia eligibility and its evidence; hours, hiring arrangement, and attendance requirements.
- Published pay or **undisclosed**; whether the candidate's minimum is met, falls within a range, or remains unconfirmed.
- Relevant CV, two concrete fit reasons, and any material gap or question.
- Source URLs and uncertainty, keeping employer claims distinct from your inference.

Save a dated Markdown shortlist under `Remote_Jobs/` and structured JSON under a dated run directory. Use a time suffix for a second run on the same day; preserve prior runs. Include rejected examples when they explain a common trap, and report actual Apify cost/status when used. Treat old saved jobs as leads to re-check, not current evidence.

Do not include credentials, private recruiting email threads, or unnecessary applicant/contact data in saved research. Record applications only after an explicit submission confirmation; a filled-in form or screenshot does not prove submission.

## Application help, when requested

Draft concise, company-specific text from the verified role and current CV. Lead with why this product or work fits, then provide concrete experience. For Flutter roles, keep mobile first and add backend, Next.js, and AI workflows as supporting strengths. Never invent motivations, metrics, qualifications, or reasons for a missed interview.

Honor form character limits. Check salary currency and annual/monthly units; for example, USD 1,300/month is USD 15,600/year. Do not guess work authorization, sponsorship, or degree answers. Refer to the candidate's actual circumstances.

Recommend the appropriate PDF and confirm a public resume link can be viewed without signing in when that is part of the task. Drafting does not authorize uploading a CV, applying, contacting a recruiter, or booking an interview. Perform those actions only when explicitly authorized.
