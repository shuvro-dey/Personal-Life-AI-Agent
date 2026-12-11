# AIVERSE — Personal Life AI Agent

AIVERSE is a bilingual personal life AI agent developed by **Team Galaxy** for the Software Engineering Design Capstone Project (SE-331) at Daffodil International University.

Most assistant applications still leave most of the work to the user. The user has to search, compare, copy information, prepare documents, remember deadlines and repeat the same steps in different places. AIVERSE follows a different rule:

> **The AI agent should do about 80% of the work. The user should do no more than 20%.**

The user's part is intentionally small:

1. Connect an account once, when a feature needs it.
2. State the need in one line.
3. Review the prepared result and approve it.

The agent handles the larger part: collecting information, reading connected sources, researching open sources, comparing options, preparing drafts and documents, creating reminders and following up. Nothing is sent, submitted, paid, booked or deleted without the user's preview and approval.

AIVERSE is designed for Bengali and English users from the beginning. It runs at zero cost and does not depend on a paid or third-party AI API.

---

## Table of Contents

- [Problem](#problem)
- [Proposed Solution](#proposed-solution)
- [Main Design Principles](#main-design-principles)
- [Features](#features)
- [How AIVERSE Works](#how-aiverse-works)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [How to Use](#how-to-use)
- [Security and Approval](#security-and-approval)
- [Testing and Verification](#testing-and-verification)
- [Honest Limitations](#honest-limitations)
- [Future Work](#future-work)
- [Team Galaxy](#team-galaxy)
- [Academic Information](#academic-information)

---

## Problem

Daily digital work is scattered across email, university portals, search engines, documents, reminders and shopping websites. A student, for example, may need to:

- check email for a teacher's assignment;
- open the university portal to confirm the deadline;
- read the assignment brief and attachments;
- search several sources for reliable information;
- prepare a document in a professional format;
- remember the submission date;
- review everything before submitting.

Each step is small, but together they take time and attention. Similar problems appear in shopping, study planning, health routines and daily planning. Existing tools often provide a screen or a chatbot answer, but the user still has to do most of the actual work.

AIVERSE was built to reduce that manual work while keeping the user in control of important decisions.

---

## Proposed Solution

AIVERSE brings 11 AI-automated features into one web application. Each feature is designed around a short user input and a prepared result.

For example:

- A teacher sends an assignment by email. The Email Agent reads the message, identifies the task and deadline, prepares the required brief and shows it for approval.
- A new assignment appears in BLC. The BLC Agent detects it, reads the instructions and creates a reminder.
- A user writes only an item, a budget and a quality level. The Shopping Assistant researches open sources, compares available products and explains the recommendation with evidence.
- A user describes a health or lifestyle situation in one line. The Habit Tracker prepares a food, exercise and routine plan, then follows up through check-ins.
- A user asks a question in Bengali or English. The AI Assistant searches several sources, compares the information and prepares one clear answer instead of returning a list of links.

Login, profile, settings and audit history support these features. They are infrastructure and are not counted as separate AI features.

---

## Main Design Principles

### 1. Agent first, chatbot second

AIVERSE is not only a question-answering chatbot. It is designed to perform tasks: read, detect, research, compare, prepare, remind and follow up.

### 2. Eighty percent agent work

The user connects once, gives a short statement and approves. The agent performs the repetitive and time-consuming parts.

### 3. Preview before action

The agent may prepare work automatically, but it must show a preview before sending an email, submitting an assignment, posting a reply, placing an order, making a payment, booking anything or deleting data.

### 4. Bengali and English together

The interface and assistant support Bengali and English. An answer requested in English stays in English, and an answer requested in Bengali stays in Bengali.

### 5. Zero-cost design

The final web version uses Python's standard library and local data. It does not require a paid AI API or another company's AI service.

### 6. Evidence instead of invented facts

Prices, deadlines and other changing facts must come from a source. The system should not invent a product price, a deadline or a result when the information is unavailable.

### 7. Honest limitations

Features that cannot be completed fully at zero cost are described honestly. AIVERSE does not pretend that a partial function is complete.

---

## Features

AIVERSE contains exactly **11 AI-automated features**.

| No. | Feature | User input | Work performed by the agent |
| --- | --- | --- | --- |
| 1 | Email Agent | Connect email once | Reads and analyses mail, detects tasks, prepares drafts and briefs |
| 2 | BLC Agent | Connect BLC once | Detects assignments and deadlines, reads briefs, prepares replies |
| 3 | Shopping Assistant | Item, budget and level | Researches and compares products, prices and sellers |
| 4 | Student Assistant | Short study request | Prepares study help, assignment support and assessment guidance |
| 5 | AI Assistant | One question | Searches many sources and prepares a clear answer |
| 6 | Document Maker | Document request or uploaded file | Creates a formatted document with Word and PDF download |
| 7 | Daily Briefing | Open or schedule briefing | Summarises deadlines, urgent mail, weather and news |
| 8 | Smart Reminder | One-line statement or detected deadline | Creates, follows up and manages reminders |
| 9 | Voice Assistant | Spoken request | Converts speech to a request and can read the answer aloud |
| 10 | Automation Rules | Rule defined by the user | Runs repeated agent actions automatically |
| 11 | Habit Tracker | One-line situation statement | Builds a routine plan and follows up with check-ins |

### 1. Email Agent

The Email Agent connects to the user's mailbox and analyses incoming messages. It tries to understand what the sender is asking for instead of only showing the email text.

It can:

- detect assignment and assessment instructions;
- identify deadlines and required files;
- read supported text, PDF and Word attachments;
- prepare an assignment brief or reply draft;
- create related reminders;
- show the prepared work for approval before anything is sent.

The agent does not send a reply or submit completed work automatically. The user reviews the result first.

### 2. BLC Agent

The BLC Agent connects to Daffodil International University's BLC portal using the normal web-login method. It watches for new course activities and deadlines.

It can:

- detect new assignments and assessments;
- read assignment instructions;
- identify submission dates and file requirements;
- prepare forum or teacher reply drafts;
- connect deadlines with Smart Reminder and Daily Briefing;
- prepare work for user review.

Nothing is posted or submitted to BLC without approval.

### 3. Shopping Assistant

The Shopping Assistant asks for only three things:

1. the item;
2. the budget in taka;
3. the preferred level: high, medium or low.

The agent then researches open sources, compares products and sellers, checks the available price evidence and recommends a suitable option. It explains why the product fits the budget and level.

Prices must come from sources. If a current price cannot be verified, the system should say so instead of inventing one. The assistant prepares an order draft, but payment and ordering require user approval.

### 4. Student Assistant

The Student Assistant supports common academic work from a short request. It can help organise study material, explain topics, prepare assignment structures and support assessment preparation.

The aim is not to hide the learning process. The assistant prepares guidance and structured material that the student can review, understand and improve.

### 5. AI Assistant

The AI Assistant answers questions by collecting information from several open sources. Depending on the question, it may check Bengali Wikipedia, English Wikipedia, Wikidata, web search results, news sources and local structured data.

It then:

- compares the information;
- prefers the more authoritative source when sources disagree;
- removes unnecessary repetition;
- organises the answer with a clear title and sections;
- follows the requested language;
- follows the requested length when the user gives one;
- avoids returning only a list of links.

Short questions can receive short answers. Detailed questions receive a fuller explanation. A request such as "explain in detail" expands the previous topic.

### 6. Document Maker

The Document Maker prepares professional documents from a user request. It can create content such as paragraphs, assignments, essays, reports and other structured documents.

Main functions include:

- clean title and section formatting;
- readable body text and lists;
- Word (`.docx`) download;
- PDF (`.pdf`) download;
- reading supported uploaded PDF, Word and text files;
- using uploaded material to prepare a requested document.

Scanned image-only documents cannot be read reliably because the zero-cost local version does not include OCR.

### 7. Daily Briefing

Daily Briefing gives the user one organised summary for the day. It can include:

- upcoming assignment and assessment deadlines;
- urgent or important email;
- reminders due that day;
- weather information;
- important news;
- other time-sensitive items detected by connected features.

The purpose is to prevent the user from opening several applications every morning just to understand what needs attention.

### 8. Smart Reminder

Smart Reminder creates reminders from user statements and detected events. A user does not need to fill a long form for every task.

It can:

- understand a one-line reminder request;
- use deadlines detected from email and BLC;
- show upcoming and overdue tasks;
- follow up when a task remains unfinished;
- connect reminders with Daily Briefing and Habit Tracker check-ins.

### 9. Voice Assistant

Voice Assistant allows the user to speak instead of typing. The spoken request is converted to text and passed to the assistant. Answers can also be read aloud when the browser supports speech output.

Voice recognition quality depends on the browser, device, microphone and language support. Bengali speech recognition may not work equally well in every browser.

### 10. Automation Rules

Automation Rules let the user define repeated actions. For example, a rule can watch for a type of email, create a reminder from a detected deadline or prepare a daily summary at a selected time.

Automation reduces repeated manual work, but the approval rule still applies. A rule cannot silently send, submit, pay, book or delete on behalf of the user.

### 11. Habit Tracker

Habit Tracker begins with a short statement about the user's situation. The agent researches suitable general wellness information and prepares a practical plan covering:

- food routine;
- exercise or physical activity;
- daily schedule;
- sleep and recovery habits;
- reminders;
- daily check-ins;
- progress review and adjustment.

Habit Tracker provides general wellness guidance only. It does not diagnose disease, prescribe medicine or replace a doctor. A user with a medical condition should consult a qualified health professional.

---

## How AIVERSE Works

The normal workflow is:

```text
User connects once
        |
        v
User gives a one-line need
        |
        v
Agent reads connected data and open sources
        |
        v
Agent researches, compares and prepares the result
        |
        v
User sees a preview
        |
        v
User approves, edits or rejects
        |
        v
Agent completes the approved action and records it
```

For knowledge questions, the agent searches several sources and prepares one organised answer. For tasks involving email, BLC, shopping or documents, it prepares the work first and waits at the approval gate.

---

## System Architecture

AIVERSE's final version is a web application. The browser interface and backend are served by the same Python application.

```text
Browser Interface
       |
       v
Python Web Server
       |
       +-- Authentication and User Profile
       +-- AI Engine and Multi-Source Retrieval
       +-- Email Connector
       +-- BLC Connector
       +-- Feature Modules
       +-- Scheduler and Automation
       +-- Document Generation
       |
       v
SQLite Database and Local Data
```

### Main components

- **Web interface:** HTML, CSS and JavaScript pages for the 11 features.
- **Python server:** Handles requests, sessions, feature actions and background work.
- **AI engine:** Understands intent, searches sources, compares information and composes answers.
- **Feature modules:** Separate modules for shopping, student support, documents, voice, tasks, automation and other functions.
- **Email connector:** Reads and analyses connected mail.
- **BLC connector:** Reads course activities, assignments and deadlines.
- **Scheduler:** Runs reminders, briefings and automation checks.
- **SQLite database:** Stores users and feature data with per-user isolation.
- **Local datasets:** Support intent matching and structured local knowledge.
- **Security layer:** Handles account validation, verification, picture password support and approval checks.

---

## Technology Stack

| Area | Technology |
| --- | --- |
| Backend | Python 3.12 |
| Backend libraries | Python standard library |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Data format | JSON, JSONL and GeoJSON where required |
| Documents | Generated Word and PDF files |
| Email | IMAP-based connection with user approval controls |
| University portal | BLC web-login connection |
| Knowledge sources | Wikipedia, Wikidata, web search, news and local datasets |
| Voice | Browser speech recognition and speech synthesis |
| Testing | Python test scripts and browser-based verification |

The final web version does not require installing third-party Python packages for normal use.

---

## Project Structure

The structure below follows the final 11-feature web version.

```text
app/
|-- server.py                 # Main web server and application entry point
|-- ai_engine.py              # AI understanding, retrieval and answer composition
|-- agent_automation.py       # Agent actions and automation support
|-- email_connect.py          # Email connection and analysis
|-- blc_connect.py            # BLC connection and deadline detection
|-- scheduler.py              # Reminders, briefing and scheduled checks
|-- db.py                     # SQLite database access
|-- small_model.py            # Local small-model support
|-- identity_validation.py    # Name and email validation
|-- verification.py           # Account verification support
|-- picture_password.py       # Picture password support
|-- captcha.py                # Captcha support
|
|-- modules/
|   |-- mod_automation.py
|   |-- mod_docgen.py
|   |-- mod_docs.py
|   |-- mod_knowledge.py
|   |-- mod_shopping.py
|   |-- mod_student.py
|   |-- mod_tasks.py
|   |-- mod_teacher_assignment.py
|   |-- mod_voice.py
|   |-- mod_zerotouch_daily.py
|   |-- mod_zerotouch_mail.py
|   `-- zt_common.py
|
|-- static/
|   |-- index.html            # Main web interface
|   |-- app.js                # Main frontend behaviour
|   |-- aiverse.js            # AIVERSE interface behaviour
|   |-- styles.css            # Main styles
|   |-- aiverse.css           # AIVERSE styles
|   `-- favicon.svg
|
|-- data/
|   |-- courses.json
|   |-- events.json
|   |-- lectures.json
|   |-- places.json
|   |-- numbers.json
|   |-- small_model.json
|   |-- small_model_training.jsonl
|   |-- wordlist_bn.json
|   `-- wordlist_en.json
|
|-- tests/                    # Feature and regression tests
|-- scripts/                  # Data collection and preparation scripts
|-- training/                 # Small-model training material
|-- API_CONTRACT.md
|-- FEATURE-COVERAGE.md
|-- SECURITY.md
|-- TEST-REPORT.md
`-- README.md
```

Runtime files such as the local database, uploads, cache files and private connection data should not be shared publicly.

> Repository note: this GitHub repository also contains earlier capstone prototype work. The final AIVERSE demonstration version is the 11-feature web application described in this README.

---

## Installation and Setup

### Requirements

- Python 3.12 or a compatible Python 3 version
- A modern web browser
- Internet access for live email, BLC, shopping research, news and multi-source knowledge retrieval

No paid AI API key is required.

### Run the application

Clone or download the project, open a terminal in the final web application folder and run:

```bash
cd app
python server.py
```

On Linux or macOS, use:

```bash
cd app
python3 server.py
```

Then open:

```text
http://localhost:8000
```

Create an account, log in and open the feature you need.

### Important setup notes

- Do not open the project through VS Code Live Server or another static file server. AIVERSE needs its own Python server.
- Keep the terminal running while using the application.
- Background reminders and scheduled checks work only while the server is running.
- Use a fresh project folder when testing a new copy.
- Do not share the runtime `data/app.db` file or private connection files with another person.
- Email and BLC features require the user to connect those accounts from inside AIVERSE.

---

## How to Use

### First use

1. Start the Python server.
2. Open `http://localhost:8000`.
3. Create an account with a real name and valid email.
4. Complete the required verification step.
5. Log in and review the 11 features.
6. Connect email or BLC only if you want to use those features.

### Example requests

**AI Assistant**

```text
Write a paragraph about Bangladesh.
```

```text
বাংলাদেশ সম্পর্কে বিস্তারিত বলো।
```

**Shopping Assistant**

```text
Item: wireless earbuds
Budget: 3000 taka
Level: medium
```

**Habit Tracker**

```text
I have been suffering from this problem for six to seven months and want a daily routine.
```

**Smart Reminder**

```text
Remind me to submit the assignment tomorrow evening.
```

**Document Maker**

```text
Write a professional assignment on the impact of artificial intelligence in education and make Word and PDF files.
```

### Approval step

When AIVERSE prepares an email, BLC action, order or another important result, it shows a preview. Check the preview carefully. Approve it only when the information is correct. If something is wrong, edit or reject it instead of approving.

---

## Security and Approval

Security is part of the project design, not an extra screen added at the end.

### Account protection

- Each user's data is separated from other users.
- Registration checks for realistic names and valid email addresses.
- Temporary email addresses are rejected.
- Real university email addresses should not be rejected only because they look unusual.
- Verification is required where the account flow asks for it.
- Picture password support adds another login protection option.

### Connected accounts

- Email and BLC are connected only by the user.
- AIVERSE should access only the account or course information needed for the selected feature.
- WhatsApp-style group access, if added in the future, must be limited to groups named by the user in advance.
- Private phone data, photos, contacts and files are not accessed unless the user explicitly provides or requests a specific item.

### Approval gate

The agent must not independently:

- send an email;
- submit an assignment;
- post a forum reply;
- place an order;
- make a payment;
- book a service;
- delete user data.

It prepares the work, shows a preview and waits for approval.

### Data sharing warning

Do not send another person a copy of a running project folder that contains a local database or private connection files. Share only a clean project package without personal runtime data.

---

## Testing and Verification

AIVERSE was tested feature by feature because a visible screen alone does not prove that the agent completed the work.

Testing covered areas such as:

- account registration and login;
- per-user data isolation;
- Bengali and English answer behaviour;
- typo-tolerant question understanding;
- multi-source answer preparation;
- document generation and downloads;
- email and BLC deadline detection;
- shopping input handling;
- reminders and daily briefing;
- voice interface behaviour;
- automation rules;
- habit plan preparation;
- approval-before-action behaviour.

The final 11-feature web version passed its recorded API smoke verification and browser rendering checks. Test material is kept in the `tests/` folder, with additional notes in `TEST-REPORT.md` and `FEATURE-COVERAGE.md`.

Testing an AI agent is different from testing a normal form-based application. A feature is considered useful only when a real input produces a correct and usable result, not when the page merely opens.

---

## Honest Limitations

AIVERSE is a capstone project and an academic prototype. Its limitations are stated clearly:

- **Shopping:** There is no free live Bangladesh shopping price API in the zero-cost version. Prices come from available open sources and may change. The system prepares an order draft instead of completing payment automatically.
- **Voice:** Speech recognition and speech output depend on browser and device support.
- **Documents:** Scanned image-only PDFs cannot be read reliably without OCR.
- **Habit Tracker:** The system cannot sense physical activity directly. It depends on user check-ins. It provides general wellness guidance, not medical diagnosis or treatment.
- **Background work:** Reminders and scheduled checks require the local web server to remain running.
- **Email and BLC:** Connected-account features depend on the provider allowing the connection and on the portal or mailbox being reachable.
- **Knowledge answers:** Open sources can contain outdated or conflicting information. AIVERSE compares sources, but important academic, medical, legal or financial information should still be checked by the user.
- **Dataset review:** The Habit Tracker dataset has not completed clinician review or full native-language review, and its accuracy target has not been measured as a production medical system.

These limits are part of the project record. They should not be hidden during demonstration or evaluation.

---

## Future Work

Possible future improvements include:

- a properly reviewed and measured health dataset;
- stronger Bengali speech recognition;
- OCR for scanned documents and images;
- official email OAuth integration;
- official university portal integration where available;
- live shopping price and stock integration through approved services;
- mobile push notifications;
- stronger automation with clearer rule history;
- improved accessibility;
- deployment with production-grade hosting, monitoring and backup;
- wider user testing with students from different departments.

Future work should keep the same principles: low user effort, clear preview, explicit approval and honest reporting.

---

## Team Galaxy

| Name | Student ID | Main responsibilities |
| --- | --- | --- |
| Shuvro Dey | 0242310005341069 | BLC Agent, Email Agent, project security, AI Assistant and Voice Assistant |
| Md. Saifullah Mansoor | 241-35-408 | Frontend, UI/UX design, feature placement, testing, Daily Briefing and Smart Reminder |
| Sumaiya Rashid | 0242310005341259 | Shopping Assistant, Habit Tracker and Student Assistant |

All three members are from Batch 42, Section A2.

---

## Academic Information

- **Project:** AIVERSE — Personal Life AI Agent
- **Team:** Team Galaxy
- **Course:** SE-331, Software Engineering Design Capstone Project
- **Department:** Department of Software Engineering
- **University:** Daffodil International University
- **Semester:** Fall 2026
- **Batch:** 42
- **Section:** A2
- **Course teacher:** Rahat Uddin Azad, Lecturer, Department of Software Engineering

---

## Final Note

AIVERSE was built around one practical question:

> If an AI agent can read, research, compare, prepare and remind, why should the user still have to do almost everything manually?

The answer in this project is a working 11-feature web agent where the user gives direction and approval, while the system performs the larger share of the work.
