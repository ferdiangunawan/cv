# Research & ATS Strategy Report: Grab Senior Software Engineer (Mobile - Flutter)
**Target Role:** Senior Software Engineer, Mobile (Flutter) — Merchant App Team  
**Job ID:** 744000138988149 | **Location:** Jakarta, Indonesia  
**Candidate:** Ferdian Gunawan  

---

## 1. Grab Merchant App Team: Deep-Dive Analysis

### Mission & Context
The **Grab Merchant App team** is one of Grab's most mission-critical engineering pillars. Unlike consumer-facing apps where sessions are occasional, the Merchant App is the **operational nervous system** for hundreds of thousands of micro-SMEs, food hawkers, restaurants, and retail franchises across Southeast Asia (GrabFood, GrabMart, GrabPay).

Key operational realities for Grab Merchant App:
1. **Zero Downtime & Rock-Solid Reliability:** If an order confirmation fails, POS printer disconnects, or app crashes during rush hour, merchants lose immediate revenue and customers get hungry.
2. **Extreme Device Diversity & Counter-Top Durability:** Merchants in Southeast Asia run the app for 10–14 hours continuously on low-to-mid-tier Android devices (1GB–3GB RAM, budget MediaTek/Snapdragon chipsets). Memory leaks, unoptimized rendering, background battery drain, and thermal throttling severely degrade merchant operations.
3. **High-Throughput Real-Time Workflows:** Live order streaming, WebSocket/MQTT notifications, instant inventory toggles, receipt generation, barcode/QR camera scanning, and offline-first transactional syncing.
4. **Point-of-Sale (POS) & Hardware Integration:** Integrating thermal receipt printers (Bluetooth/USB/Network), cash drawers, card terminals, and camera scanners via native platform bridges.

---

## 2. Grab's Evaluation Criteria & Exact JD Requirements Mapping

| Grab Job Requirement | Candidate Evidence & Achievements | Strategic CV Placement |
| :--- | :--- | :--- |
| **5+ (6+) Years Flutter & Dart Mastery** | 6+ years across Kick Avenue, RSM Medical, Dealls (YC W22), Majoo, Smartven, Garapin; authored published Flutter packages on pub.dev. | Executive Summary, Technical Skills, Experience sections. |
| **Architecture: Clean, Scalable Solutions (MVVM, Dependency Injection, State Management)** | Applied MVVM, Clean Architecture, Bloc/Riverpod reactive paradigms across multiple production apps with 100K+ users. | Architected scalable module boundaries, dependency injection, and decoupled presentation/business logic. |
| **App Performance & Device Metrics (Response time, battery, storage impact, memory leaks)** | Slashed IPA & APK size by **42% (~119MB to 68MB)**; resolved memory leaks, GPU rendering bottlenecks, and nested list scrolling jank. | Highlighted in Kick Avenue lead bullet points and Technical Competencies. |
| **Native Engineering & Bridging (MethodChannel, Swift, Kotlin)** | Resolved **Android R8 code shrinker** & ProGuard reflection issues; migrated iOS builds to **Swift Package Manager (SPM)**; built custom **MethodChannel** bridges for camera/hardware. | Explicitly highlighted under Kick Avenue and Technical Skills. |
| **Merchant / POS Domain Relevance** | Built core Point-of-Sale (POS) features and led UI revamp at **Majoo Indonesia** (SME/Merchant cashier app). Built warehouse inventory & client B2B system at **RSM Medical**. | Prominently featured under Majoo POS and RSM Medical. |
| **Testing, Quality & CI/CD Pipelines** | Automated pipelines via **Codemagic** and **Xcode Cloud**; unit, widget & **Patrol** E2E tests; Shorebird OTA updates. | Work experience and CI/CD skill categories. |
| **Production Observability & On-Call Troubleshooting** | Managed **Crashlytics**, **Sentry**, and **Grafana** for on-call incident triage; conducted safe data remediation scripts and rapid fullstack hotfixes; structured RCA. | Work experience at Kick Avenue and Dealls. |
| **Cloud Architecture & Identity (AWS)** | Integrated **AWS Amplify** and **AWS Cognito** for secure mobile authentication, user pools, and token management. | Technical Competencies and Kick Avenue experience. |
| **Modern AI-Assisted Engineering** | Daily proficient use of **Codex**, **Claude Code**, custom **MCP** servers, skills, and orchestrators for review and scoring bots. | Matches Grab's explicit JD requirement: *"Cursor \| Claude \| CodeX"*. |
| **Cross-Stack Contributions (Next.js, Laravel, Go)** | Contributed to **Laravel**, **Next.js**, and **Golang** backend repos to co-design lean API contracts, eliminate payload bloat, and resolve cross-team bottlenecks. | Accurately positioned as fullstack agility without overclaiming. |
| **Product & Growth Impact Metrics** | +24% PDP purchase funnel initiation; 3x weekly web-to-app installs; +47% shoppers to checkout. | Lead impact bullet points with verified metrics. |

---

## 3. ATS Screening Mechanics & Optimization Tactics

### What ATS Parsers (SmartRecruiters / Greenhouse / Workday) Look For:
1. **Clean Structural Hierarchy:** Standard headings (`PROFESSIONAL SUMMARY`, `CORE TECHNICAL COMPETENCIES`, `WORK EXPERIENCE`, `OPEN SOURCE PACKAGES & DEVELOPER ECOSYSTEM`, `EDUCATION & HONORS`) prevent parser confusion.
2. **Single-Column Linear Flow:** Multi-column layouts and complex nested tables cause ATS scanners to read across columns horizontally, scrambling text. Our LaTeX layout uses a strict single-column flow.
3. **Exact Keyword Matches:** ATS algorithms score resumes based on exact term frequencies and context. We include exact terminology from the JD: `Flutter`, `Dart`, `MVVM`, `Dependency Injection`, `Bloc`, `Riverpod`, `MethodChannel`, `R8`, `Swift Package Manager`, `Codemagic`, `Sentry`, `Crashlytics`, `Unit Testing`, `Integration Testing`.
4. **Standard Font & Clean Character Encoding:** Typeset using standard Unicode encoding (`T1` fontenc, clean standard typefaces) with word-break hyphens disabled to prevent ATS token truncation.
5. **Metric-Driven Bullet Points (Google XYZ Formula):**  
   *Accomplished [X] as measured by [Y] by doing [Z].* Every bullet starts with a strong action verb, details technical complexity, and concludes with quantifiable business/system impact.

---

## 4. Key Candidate Customizations & Strategic Alignment

1. **Consolidated High-Impact Kick Avenue Architecture (10 Bullets):** Streamlined from 14 individual bullets into 10 cohesive, high-impact bullet points, eliminating bullet fatigue while preserving 100% of all metrics and technical keywords.
2. **Android R8 & Bundle Size Reduction (-42%):** Combined Android R8 code shrinker, minification, obfuscation, and custom ProGuard reflection keep-rules with the 42% bundle size reduction (~119MB to 68MB).
3. **iOS SPM Migration:** Documented under Kick Avenue as modernizing iOS dependency management from CocoaPods to Swift Package Manager (SPM), reducing CI/CD build times by 35% and eliminating podfile lockfile sync issues.
4. **MethodChannel / Native Platform Bridging:** Highlighted in TCG Pokémon Scanner architecture and native device integrations (Swift/AVFoundation, Kotlin/CameraX), sustaining 99.9% crash-free stability.
5. **2025 Career Gap Bridged (RSM Medical):** Added Head of IT & Operations tenure (May 2025 – Aug 2025), building inventory systems, administrative portals, and client B2B mobile/web applications.
6. **Accurate Separate Company Timelines (Smartven & Garapin):** Separated into distinct company entries reflecting actual employment: Smartven (Full-time Frontend Engineer, Jan 2022 – Apr 2022, building smart vending PWAs and Android Flutter) and Garapin (Part-time Fullstack Engineer, Feb 2020 – Jan 2023, building manufacturer e-commerce using Flutter and Node.js).
7. **Release Architecture & Testing (Patrol, Shorebird, Codemagic):** Architected multi-tiered client release mechanisms incorporating Patrol E2E UI automation, Shorebird silent Over-The-Air (OTA) partial code-pushes, and remote-config force updates.
8. **Agentic Workflow Automation & AI Systems:** Developed custom skills, Model Context Protocol (MCP) servers, and agent orchestrators to automate repetitive engineering workflows (automated code review bots, scoring agents, and pre-merge verification), accelerating confident production shipping.
9. **Cloud Identity (AWS Amplify, Cognito) & Fullstack Contributions:** Integrated AWS Amplify and Cognito for secure user authentication; contributed to Next.js, Laravel, and Golang backend services to co-design lean JSON API schemas and eliminate payload bottlenecks.
10. **Observability & On-Call (Grafana, Sentry):** Monitored real-time system performance and error telemetry via Grafana and Sentry; served as primary on-call lead executing safe data remediation scripts and rapid fullstack hotfixes.
11. **Production Impact Numbers:**
    - Redesigned PDP (+24% purchase-funnel initiation via GA4 drop-off analysis) & checkout journey (+47% shoppers to checkout).
    - Grew weekly web-to-app installs **3x in six weeks** via contextual install banners.
    - Slashed app bundle size by **42%** (~119MB to 68MB).

---

## 5. Grab Interview Prep: Battery Drain & Device Health Knowledge Points

Grab's Merchant App is kept open on cashier counter tablets for 10–14 continuous hours. Interviewers frequently probe into **battery consumption, thermal throttling, and hardware longevity**. Here are the core technical points to articulate:

1. **Display & Rendering (GPU / Rasterization):**
   - *Problem:* Constant unneeded rebuilds keep the GPU active, causing thermal buildup and battery drain.
   - *Solution:* Audit widget trees using Flutter DevTools Performance view; wrap static trees with `const`; use `RepaintBoundary` around high-frequency animated elements (e.g., pulsing order alert indicators); avoid excessive `Opacity` widgets (prefer `Color.withOpacity` or `fadeTransition`) and avoid expensive saveLayers.
2. **Network Polling vs. Push Sockets (CPU / Radio Wakeups):**
   - *Problem:* Frequent HTTP polling forces the device cellular/WiFi radio chip to transition to high-power states repeatedly, which drains battery exponentially.
   - *Solution:* Transition from polling to WebSocket or MQTT long-lived connections with lightweight ping/pong heartbeats; implement intelligent backoff and batch non-urgent telemetry (analytics/logs) before dispatching.
3. **Background Services & Wakelocks:**
   - *Problem:* Improper use of `WAKE_LOCK` keeps CPU cores running at maximum clock frequency even when the merchant screen is dimmed or inactive.
   - *Solution:* Restrict `WAKE_LOCK` strictly to high-priority audio order alarms; release locks immediately once handled; leverage WorkManager (Android) and BackgroundTasks (iOS) for deferred sync.
4. **Native Hardware & Peripherals (Bluetooth / USB / Camera):**
   - *Problem:* Keeping thermal printer Bluetooth scans or Camera preview active indefinitely burns significant battery.
   - *Solution:* Close camera preview controller when the scanner modal is dismissed; stop BLE device discovery scans once paired; use connection timeouts for thermal receipt printers.
5. **Memory Churn & Garbage Collection (GC):**
   - *Problem:* Frequent allocation of large temporary objects in stream transformations or JSON deserialization triggers aggressive GC cycles, consuming CPU spikes.
   - *Solution:* Use object pooling or reuse buffers for barcode/camera frames; parse large JSON payloads in background isolates (`compute()`); profile with Dart Memory DevTools.
