# Product Specification: Open-Source SEO Content Automation SaaS

## 1. Product Overview

Build an open-source, local-first SEO content automation tool.

The product connects to Google Search Console, analyzes real search data from a client website, detects SEO content opportunities, groups similar queries into meaningful topics, and uses AI to generate blog briefs, articles, metadata, internal links, FAQs, schema suggestions, and associated images.

The system should work either manually, when the user clicks “Run Analysis”, or automatically on a schedule.

The main goal is to help agencies or website owners turn existing Google Search Console visibility into useful content that can improve rankings and organic traffic.

This is not a generic AI blog generator. It is a data-driven content engine based on real search queries from the client’s own website.

---

# 2. Core Product Goals

## Primary Goals

1. Connect to Google Search Console.
2. Pull search query data:

   * query
   * page URL
   * impressions
   * clicks
   * CTR
   * average position
   * date range
3. Detect long-tail, question-based, and low-hanging SEO opportunities.
4. Group similar queries into content topics to avoid creating too many similar articles.
5. Check existing site content to avoid duplicates.
6. Decide whether to:

   * create a new article
   * improve an existing page
   * skip the opportunity
7. Generate SEO briefs and full blog drafts using AI.
8. Generate or suggest images for the article.
9. Export drafts to Markdown, HTML, or CMS-ready format.
10. Track rankings and performance after publishing.
11. Learn from previous results to improve future suggestions.

---

# 3. Target Users

## Main Users

### SEO Agencies

They manage multiple client websites and want a repeatable process for finding and producing content opportunities.

### Freelance SEO Consultants

They want to reduce manual Search Console research and speed up content production.

### Website Owners

They want to improve organic traffic without needing a full SEO team.

---

# 4. Product Type

This should be a local-first open-source app.

Recommended structure:

```text
seo-content-engine/
  backend/
    app/
      api/
      core/
      db/
      services/
      workers/
      ai/
      connectors/
      models/
      schemas/
    main.py
  frontend/
    src/
      pages/
      components/
      api/
      stores/
      types/
  data/
    app.sqlite
    exports/
    images/
    logs/
  docker-compose.yml
  README.md
```

---

# 5. Technology Stack

## Backend

Use:

```text
Python
FastAPI
SQLite
SQLAlchemy or SQLModel
Alembic for migrations
Pydantic
Google Search Console API
BeautifulSoup / trafilatura / readability-lxml for page extraction
APScheduler or Celery-compatible lightweight scheduler
OpenAI-compatible LLM client
```

Optional:

```text
Playwright for rendered page crawling
FAISS or SQLite vector extension for embeddings
```

## Frontend

Use:

```text
React
Vite
TypeScript
Tailwind CSS
shadcn/ui
React Query or TanStack Query
```

## Storage

Use local SQLite only.

No login system required.

Authentication to Google Search Console should happen through one of these methods:

1. OAuth client credentials flow for local use.
2. Service account JSON upload, where possible.
3. User-provided Google API credentials file.

The app should store credentials locally and securely enough for a local open-source tool.

---

# 6. Key Product Concepts

## Project

A project represents one website/client.

Fields:

```text
id
name
site_url
gsc_property_url
language
country
brand_terms
excluded_terms
target_products_services
tone_of_voice
cms_type
created_at
updated_at
```

Examples:

```text
Project: Client A
Site URL: https://example.com
GSC Property: sc-domain:example.com
Language: English
Country: US
Brand Terms: example, exampleapp
Excluded Terms: login, pricing support, careers
```

---

## Search Query

A query pulled from Google Search Console.

Fields:

```text
id
project_id
query
page_url
clicks
impressions
ctr
position
date_from
date_to
is_branded
is_question
is_long_tail
intent
status
created_at
```

---

## Opportunity

An SEO opportunity detected from one or more search queries.

Fields:

```text
id
project_id
title
primary_query
related_queries
target_page_url
recommended_action
opportunity_type
intent
priority_score
difficulty_score
business_relevance_score
content_gap_score
status
created_at
updated_at
```

Recommended action values:

```text
create_new_article
improve_existing_page
add_faq_section
add_internal_links
skip
```

Opportunity types:

```text
long_tail_keyword
question_keyword
low_ctr_high_impression
position_5_to_20
content_gap
supporting_article
```

---

## Topic Cluster

A group of similar queries/opportunities.

The system should not create one article per query. It should group similar search intent into one content topic.

Example:

```text
Queries:
- how to recover abandoned carts
- abandoned cart email strategy
- abandoned cart automation examples
- best abandoned cart emails ecommerce

Grouped Topic:
"How to Build an Abandoned Cart Email Automation for Ecommerce"
```

Fields:

```text
id
project_id
name
main_intent
primary_query
queries_json
suggested_article_title
status
created_at
```

---

## Content Brief

A structured plan for the article.

Fields:

```text
id
project_id
opportunity_id
topic_cluster_id
title
slug
primary_keyword
secondary_keywords
search_intent
target_audience
outline_json
internal_links_json
recommended_cta
meta_title
meta_description
faq_json
schema_type
status
created_at
updated_at
```

---

## Article Draft

Generated article content.

Fields:

```text
id
project_id
brief_id
title
slug
markdown_content
html_content
status
quality_score
seo_score
human_review_notes
created_at
updated_at
```

Statuses:

```text
draft
needs_review
approved
exported
published
rejected
```

---

## Image Asset

Image generated or suggested for the article.

Fields:

```text
id
project_id
article_id
prompt
image_path
alt_text
status
created_at
```

---

## Performance Snapshot

Post-publication tracking.

Fields:

```text
id
project_id
article_id
url
query
clicks
impressions
ctr
position
date_from
date_to
created_at
```

---

# 7. Core Workflows

## Workflow 1: Project Setup

User should be able to:

1. Create a new project.
2. Add website URL.
3. Connect Google Search Console.
4. Select GSC property.
5. Add brand terms.
6. Add excluded terms.
7. Add description of products/services.
8. Add tone of voice instructions.
9. Choose target language and country.
10. Save project.

Frontend page:

```text
/projects/new
/projects/:id/settings
```

---

## Workflow 2: Search Console Data Import

The backend should pull data from Google Search Console.

User options:

```text
Date range:
- last 7 days
- last 28 days
- last 3 months
- custom

Dimensions:
- query
- page
- date optional

Filters:
- country optional
- device optional
- page contains optional
```

Backend service:

```python
GSCService.fetch_search_analytics(project_id, date_from, date_to)
```

The service should store imported rows in SQLite.

Avoid duplicate imports by using a uniqueness rule:

```text
project_id + query + page_url + date_from + date_to
```

---

## Workflow 3: Query Classification

After import, classify each query.

The system should detect:

```text
is_branded
is_question
is_long_tail
intent
commercial relevance
query topic
```

Question detection can use simple rules first:

```text
Queries starting with:
how
what
why
when
where
which
can
does
do
is
are
should
best
examples
guide
```

Long-tail detection:

```text
word_count >= 4
OR query contains specific modifiers
OR query has low competition and clear intent
```

Branded detection:

```text
query contains project.brand_terms
```

Intent values:

```text
informational
commercial
transactional
navigational
support
unknown
```

Use both rule-based logic and LLM classification.

---

## Workflow 4: Opportunity Detection

The system should detect SEO opportunities based on Search Console data.

Default opportunity rules:

### Rule 1: Ranking Positions 5–20

Queries where:

```text
position >= 5
position <= 20
impressions >= minimum threshold
not branded
```

These are close enough to improve.

---

### Rule 2: High Impressions, Low CTR

Queries where:

```text
impressions >= threshold
ctr < expected CTR for position
not branded
```

This may suggest poor title/meta, poor content match, or weak snippet.

---

### Rule 3: Question-Based Queries

Queries where:

```text
is_question = true
impressions > threshold
```

These are good for blog articles or FAQ sections.

---

### Rule 4: Long-Tail Keywords

Queries where:

```text
is_long_tail = true
position <= 30
impressions > threshold
```

These can often rank faster with focused content.

---

### Rule 5: Existing Page Support

Queries already linked to a page but not ranking well.

Recommended action may be:

```text
improve_existing_page
add_faq_section
add_internal_links
```

---

# 8. Opportunity Scoring

Each opportunity should receive a score from 0 to 100.

Suggested scoring formula:

```text
priority_score =
  ranking_potential_score * 0.30
+ impression_score * 0.20
+ ctr_gap_score * 0.15
+ business_relevance_score * 0.20
+ content_gap_score * 0.15
```

## Ranking Potential Score

Higher score for positions 5–20.

Example:

```text
position 5–10 = high
position 11–20 = medium-high
position 21–30 = medium
position > 30 = low
```

## Impression Score

Normalize impressions relative to project data.

## CTR Gap Score

Compare actual CTR with expected CTR for average position.

Simple default expected CTR table:

```text
position 1: 28%
position 2: 15%
position 3: 11%
position 4: 8%
position 5: 6%
position 6–10: 3–5%
position 11–20: 1–2%
```

## Business Relevance Score

Use LLM and project settings.

Prompt should check whether the query matches:

```text
products
services
audience
commercial goals
authority
content strategy
```

## Content Gap Score

Higher if:

```text
no existing page fully answers the query
existing page only partially answers it
competitor-like topic is missing
```

---

# 9. Query Grouping / Topic Clustering

This is critical.

The system must avoid creating infinite articles for small query differences.

## Grouping Strategy

Use a hybrid approach:

1. Normalize queries.
2. Remove stop words.
3. Detect same root intent.
4. Use embeddings for semantic similarity.
5. Use LLM to validate clusters.
6. Assign one primary query per cluster.
7. Generate one article per cluster.

## Query Normalization

Examples:

```text
"how to create abandoned cart email"
"how do I create abandoned cart emails"
"abandoned cart email setup"
```

Should become one topic cluster.

## Clustering Rules

Group queries if:

```text
semantic similarity >= 0.82
AND same search intent
AND same likely article answer
```

Do not group if:

```text
same keyword but different intent
different audience
different product/service
different funnel stage
```

Example:

```text
"email marketing automation pricing"
```

should not be grouped with:

```text
"how email marketing automation works"
```

because pricing and education are different intents.

## Topic Cluster Output

Each cluster should produce:

```text
cluster_name
primary_query
secondary_queries
search_intent
recommended_article_title
recommended_action
reason_for_grouping
```

---

# 10. Website Content Analysis

The app should inspect the client website to understand existing content.

## Required Features

1. Crawl the homepage.
2. Crawl important internal pages.
3. Extract title, meta description, headings, body text.
4. Store page content locally.
5. Detect whether a query is already answered.
6. Recommend improving an existing page instead of creating duplicate content.

## Crawler Limits

Default:

```text
max_pages_per_project = 100
max_depth = 2
same_domain_only = true
ignore_query_params = true
respect_robots_txt = true
```

## Stored Page Fields

```text
id
project_id
url
title
meta_description
h1
headings_json
content_text
content_hash
last_crawled_at
```

---

# 11. Content Decision Engine

For each topic cluster, decide:

```text
create_new_article
improve_existing_page
add_faq_to_existing_page
skip
```

Decision examples:

## Create New Article

Use when:

```text
no existing page covers the topic
query is informational
topic supports products/services
ranking potential is good
```

## Improve Existing Page

Use when:

```text
a page already ranks for the query
page partially answers the intent
query has impressions but low CTR
page is commercially important
```

## Add FAQ Section

Use when:

```text
query is question-based
existing page is relevant
answer is short
full article is unnecessary
```

## Skip

Use when:

```text
query is branded
query is irrelevant
query is too low-value
query has unclear intent
query conflicts with business positioning
query belongs to customer support/private docs
```

---

# 12. AI / LLM Usage

The product should use AI for:

1. Query classification.
2. Business relevance scoring.
3. Topic clustering validation.
4. Search intent analysis.
5. Content brief generation.
6. Article generation.
7. Internal link suggestions.
8. Meta title and description.
9. FAQ generation.
10. Schema suggestions.
11. Image prompt generation.
12. Content quality review.

## LLM Provider

Use an OpenAI-compatible interface.

Settings should allow:

```text
provider
api_key
model
temperature
max_tokens
base_url
```

This allows users to use:

```text
OpenAI
Azure OpenAI
OpenRouter
Local LLM through Ollama or LM Studio
```

---

# 13. Prompt Modules

Create reusable prompt templates.

Recommended files:

```text
backend/app/ai/prompts/
  classify_query.md
  score_business_relevance.md
  cluster_queries.md
  create_content_brief.md
  write_article.md
  review_article.md
  generate_image_prompt.md
  suggest_internal_links.md
```

---

## Prompt: Query Classification

Input:

```text
query
page_url
clicks
impressions
ctr
position
project products/services
brand terms
```

Output JSON:

```json
{
  "is_branded": false,
  "is_question": true,
  "is_long_tail": true,
  "intent": "informational",
  "topic": "abandoned cart automation",
  "business_relevance_score": 85,
  "reasoning": "The query matches the client's ecommerce automation product."
}
```

---

## Prompt: Content Brief Generation

Input:

```text
primary query
secondary queries
search intent
existing page content
project tone
products/services
recommended action
```

Output JSON:

```json
{
  "title": "How to Build an Abandoned Cart Email Automation for Ecommerce",
  "slug": "abandoned-cart-email-automation",
  "primary_keyword": "abandoned cart email automation",
  "secondary_keywords": [
    "abandoned cart email strategy",
    "abandoned cart automation examples"
  ],
  "search_intent": "The user wants practical guidance on setting up abandoned cart automation.",
  "target_audience": "Ecommerce store owners and marketers",
  "outline": [
    {
      "heading": "What is abandoned cart email automation?",
      "notes": "Explain simply."
    },
    {
      "heading": "Why abandoned carts happen",
      "notes": "Mention common reasons."
    },
    {
      "heading": "Recommended abandoned cart email flow",
      "notes": "Give 3-email sequence."
    }
  ],
  "internal_links": [
    {
      "url": "/features/email-automation",
      "anchor": "email automation for ecommerce"
    }
  ],
  "meta_title": "Abandoned Cart Email Automation for Ecommerce",
  "meta_description": "Learn how to build an abandoned cart email automation that recovers lost sales and improves ecommerce revenue.",
  "faq": [
    {
      "question": "How many abandoned cart emails should I send?",
      "answer": "Most stores start with a 2-3 email sequence."
    }
  ],
  "schema_type": "Article + FAQPage"
}
```

---

## Prompt: Article Generation

Output should be Markdown.

The article must:

```text
directly answer the primary search query
include secondary queries naturally
match the client tone
reference client services/products only when relevant
avoid generic filler
include useful examples
include internal link placeholders
include FAQs
include meta title and meta description separately
```

Avoid:

```text
keyword stuffing
fake statistics
unsupported claims
generic AI introductions
overly long paragraphs
duplicating existing page content
```

---

# 14. Image Generation

The product should support image creation for each article.

## Image Options

Allow:

```text
generate image prompt only
generate image through selected provider
upload custom image manually
skip image
```

## Image Prompt Generation

The AI should generate:

```text
hero image prompt
social sharing image prompt
optional diagram prompt
alt text
```

Example output:

```json
{
  "hero_image_prompt": "A clean ecommerce dashboard showing an abandoned cart recovery flow, modern SaaS interface, warm colors, no text",
  "alt_text": "Illustration of an ecommerce abandoned cart automation workflow",
  "recommended_style": "modern SaaS illustration"
}
```

## Image Storage

Generated images should be saved locally:

```text
data/images/{project_id}/{article_id}/hero.png
```

---

# 15. Export / Publishing

Initial version should support export, not full CMS publishing.

## Export Formats

Support:

```text
Markdown
HTML
JSON
ZIP package
```

Each article export should include:

```text
article.md
article.html
metadata.json
image files
brief.json
```

## Later CMS Integrations

Prepare architecture for:

```text
WordPress
Webflow
Shopify blog
Contentful
Strapi
Ghost
```

But do not require these in MVP.

---

# 16. Scheduling

The app should be able to run manually or automatically.

## Manual Runs

User clicks:

```text
Run Search Console Import
Analyze Opportunities
Generate Drafts
```

## Automated Runs

Support schedule settings:

```text
disabled
daily
weekly
monthly
custom cron
```

Use APScheduler.

Scheduled jobs:

```text
import_gsc_data
crawl_website
detect_opportunities
generate_briefs
optional_generate_drafts
track_performance
```

Important:

Draft generation should not run automatically unless the user enables it.

Default automation should only detect opportunities and generate briefs.

---

# 17. Frontend Pages

## Dashboard

Route:

```text
/
```

Shows:

```text
total projects
new opportunities
drafts waiting for review
articles exported
ranking improvements
recent runs
```

---

## Projects

Route:

```text
/projects
```

Shows project list.

Actions:

```text
create project
open project
delete project
edit settings
```

---

## Project Dashboard

Route:

```text
/projects/:id
```

Shows:

```text
GSC connection status
last import date
total queries imported
top opportunities
drafts
performance summary
```

---

## Search Queries

Route:

```text
/projects/:id/queries
```

Table columns:

```text
query
page
clicks
impressions
CTR
position
intent
branded
question
long-tail
status
```

Filters:

```text
position range
impressions
CTR
intent
branded yes/no
question yes/no
long-tail yes/no
```

---

## Opportunities

Route:

```text
/projects/:id/opportunities
```

Table columns:

```text
title
primary query
type
recommended action
priority score
business relevance
status
```

Actions:

```text
view details
generate brief
mark skipped
approve
```

---

## Topic Clusters

Route:

```text
/projects/:id/clusters
```

Shows grouped query clusters.

Each cluster should show:

```text
primary query
related queries
intent
recommended title
recommended action
article already generated yes/no
```

---

## Brief Editor

Route:

```text
/projects/:id/briefs/:briefId
```

User can edit:

```text
title
slug
outline
keywords
internal links
CTA
meta title
meta description
FAQ
schema type
```

Actions:

```text
generate article
save brief
approve brief
```

---

## Article Editor

Route:

```text
/projects/:id/articles/:articleId
```

Markdown editor with preview.

Sections:

```text
article content
SEO metadata
FAQs
internal links
image prompts
generated images
quality review
export options
```

Actions:

```text
regenerate section
regenerate full article
approve
reject
export
```

---

## Settings

Route:

```text
/settings
```

Global settings:

```text
LLM provider
LLM API key
default model
Google Search Console credentials
scheduler settings
export folder
image provider
```

---

# 18. Backend API Endpoints

## Projects

```http
GET /api/projects
POST /api/projects
GET /api/projects/{project_id}
PUT /api/projects/{project_id}
DELETE /api/projects/{project_id}
```

---

## Google Search Console

```http
POST /api/projects/{project_id}/gsc/connect
GET /api/projects/{project_id}/gsc/properties
POST /api/projects/{project_id}/gsc/import
GET /api/projects/{project_id}/gsc/imports
```

---

## Website Crawl

```http
POST /api/projects/{project_id}/crawl
GET /api/projects/{project_id}/pages
GET /api/projects/{project_id}/pages/{page_id}
```

---

## Queries

```http
GET /api/projects/{project_id}/queries
POST /api/projects/{project_id}/queries/classify
```

---

## Opportunities

```http
POST /api/projects/{project_id}/opportunities/detect
GET /api/projects/{project_id}/opportunities
GET /api/opportunities/{opportunity_id}
PUT /api/opportunities/{opportunity_id}
POST /api/opportunities/{opportunity_id}/skip
```

---

## Topic Clusters

```http
POST /api/projects/{project_id}/clusters/generate
GET /api/projects/{project_id}/clusters
GET /api/clusters/{cluster_id}
```

---

## Briefs

```http
POST /api/clusters/{cluster_id}/brief
GET /api/projects/{project_id}/briefs
GET /api/briefs/{brief_id}
PUT /api/briefs/{brief_id}
```

---

## Articles

```http
POST /api/briefs/{brief_id}/article
GET /api/projects/{project_id}/articles
GET /api/articles/{article_id}
PUT /api/articles/{article_id}
POST /api/articles/{article_id}/review
POST /api/articles/{article_id}/approve
POST /api/articles/{article_id}/export
```

---

## Images

```http
POST /api/articles/{article_id}/image-prompt
POST /api/articles/{article_id}/generate-image
GET /api/articles/{article_id}/images
```

---

## Scheduler

```http
GET /api/scheduler/jobs
POST /api/scheduler/jobs
PUT /api/scheduler/jobs/{job_id}
DELETE /api/scheduler/jobs/{job_id}
```

---

# 19. SQLite Schema

Use migrations.

Suggested tables:

```text
projects
gsc_credentials
gsc_import_runs
search_queries
website_pages
opportunities
topic_clusters
content_briefs
articles
image_assets
performance_snapshots
scheduler_jobs
ai_logs
export_logs
```

---

## projects

```sql
CREATE TABLE projects (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  site_url TEXT NOT NULL,
  gsc_property_url TEXT,
  language TEXT DEFAULT 'en',
  country TEXT,
  brand_terms TEXT,
  excluded_terms TEXT,
  target_products_services TEXT,
  tone_of_voice TEXT,
  cms_type TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

---

## search_queries

```sql
CREATE TABLE search_queries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  query TEXT NOT NULL,
  page_url TEXT,
  clicks INTEGER DEFAULT 0,
  impressions INTEGER DEFAULT 0,
  ctr REAL DEFAULT 0,
  position REAL DEFAULT 0,
  date_from TEXT,
  date_to TEXT,
  is_branded INTEGER DEFAULT 0,
  is_question INTEGER DEFAULT 0,
  is_long_tail INTEGER DEFAULT 0,
  intent TEXT,
  topic TEXT,
  status TEXT DEFAULT 'new',
  created_at TEXT NOT NULL,
  FOREIGN KEY(project_id) REFERENCES projects(id)
);
```

---

## opportunities

```sql
CREATE TABLE opportunities (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  title TEXT NOT NULL,
  primary_query TEXT,
  related_queries TEXT,
  target_page_url TEXT,
  recommended_action TEXT,
  opportunity_type TEXT,
  intent TEXT,
  priority_score REAL DEFAULT 0,
  difficulty_score REAL DEFAULT 0,
  business_relevance_score REAL DEFAULT 0,
  content_gap_score REAL DEFAULT 0,
  status TEXT DEFAULT 'new',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(project_id) REFERENCES projects(id)
);
```

---

## topic_clusters

```sql
CREATE TABLE topic_clusters (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  main_intent TEXT,
  primary_query TEXT,
  queries_json TEXT,
  suggested_article_title TEXT,
  recommended_action TEXT,
  status TEXT DEFAULT 'new',
  created_at TEXT NOT NULL,
  FOREIGN KEY(project_id) REFERENCES projects(id)
);
```

---

## content_briefs

```sql
CREATE TABLE content_briefs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  opportunity_id INTEGER,
  topic_cluster_id INTEGER,
  title TEXT NOT NULL,
  slug TEXT,
  primary_keyword TEXT,
  secondary_keywords TEXT,
  search_intent TEXT,
  target_audience TEXT,
  outline_json TEXT,
  internal_links_json TEXT,
  recommended_cta TEXT,
  meta_title TEXT,
  meta_description TEXT,
  faq_json TEXT,
  schema_type TEXT,
  status TEXT DEFAULT 'draft',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

---

## articles

```sql
CREATE TABLE articles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  brief_id INTEGER NOT NULL,
  title TEXT NOT NULL,
  slug TEXT,
  markdown_content TEXT,
  html_content TEXT,
  status TEXT DEFAULT 'draft',
  quality_score REAL DEFAULT 0,
  seo_score REAL DEFAULT 0,
  human_review_notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

---

# 20. Background Jobs

Each long-running task should be handled as a job.

Job examples:

```text
gsc_import
query_classification
website_crawl
opportunity_detection
topic_clustering
brief_generation
article_generation
image_generation
performance_tracking
export
```

Create a basic job table:

```text
id
project_id
job_type
status
progress
message
started_at
finished_at
error
```

Statuses:

```text
queued
running
completed
failed
cancelled
```

Frontend should show progress.

---

# 21. AI Logs

Store AI calls for debugging.

Fields:

```text
id
project_id
task_type
model
input_json
output_json
tokens_input
tokens_output
cost_estimate
created_at
```

This is important because the product is open-source and users need visibility into what the AI did.

---

# 22. Quality Review

Before marking an article as ready, run an AI review.

Review should score:

```text
search intent match
usefulness
specificity
client tone match
SEO quality
risk of duplication
internal link quality
CTA relevance
```

Output:

```json
{
  "quality_score": 84,
  "seo_score": 78,
  "issues": [
    "The introduction is too generic.",
    "The article should include more examples from ecommerce."
  ],
  "recommended_fixes": [
    "Rewrite introduction to directly answer the query.",
    "Add a sample abandoned cart flow."
  ],
  "ready_for_review": true
}
```

---

# 23. MVP Scope

## MVP Must Include

1. Local SQLite database.
2. Project creation.
3. Google Search Console connection.
4. Search query import.
5. Query classification.
6. Opportunity detection.
7. Query grouping into topic clusters.
8. Website crawl.
9. Content brief generation.
10. Article generation.
11. Markdown editor.
12. Export to Markdown/HTML/JSON.
13. Basic ranking tracking.
14. Manual run buttons.
15. Simple scheduler.
16. AI logs.

---

## MVP Can Exclude

For first version, do not build:

```text
multi-user login
billing
team permissions
full CMS publishing
advanced competitor analysis
advanced backlink analysis
SERP scraping
full vector database
complex image editing
advanced analytics dashboards
```

---

# 24. Important Product Rules

## Rule 1: Do Not Generate One Article Per Query

Always group similar queries first.

Bad:

```text
Article 1: how to create abandoned cart email
Article 2: abandoned cart email setup
Article 3: abandoned cart email examples
```

Good:

```text
One article:
"How to Build an Abandoned Cart Email Automation for Ecommerce"
```

---

## Rule 2: Prefer Improving Existing Pages When Relevant

If a page already ranks for the query and partially answers the search intent, recommend improving the page instead of creating a new article.

---

## Rule 3: Skip Bad Queries

Skip:

```text
branded terms
irrelevant searches
very low impression terms
private/support queries
queries unrelated to the client’s business
queries with unclear intent
```

---

## Rule 4: Human Review First

Generated articles should default to:

```text
needs_review
```

Do not auto-publish in MVP.

---

## Rule 5: Be Transparent

The UI should show why an opportunity was recommended.

Example:

```text
Recommended because:
- Query ranks in position 11.4
- 2,300 impressions in the last 3 months
- CTR is only 0.8%
- Query is informational
- No existing page fully answers this topic
```

---

# 25. Recommended Implementation Order

## Phase 1: Foundation

1. Create FastAPI backend.
2. Create React frontend.
3. Add SQLite models.
4. Add project CRUD.
5. Add settings page.
6. Add local config storage.

---

## Phase 2: Google Search Console

1. Add GSC credential setup.
2. List available properties.
3. Import search analytics.
4. Store search query rows.
5. Build queries table in frontend.

---

## Phase 3: Analysis Engine

1. Add query classification.
2. Add opportunity detection rules.
3. Add opportunity scoring.
4. Add opportunities UI.
5. Add skip/approve actions.

---

## Phase 4: Website Crawl

1. Crawl website pages.
2. Extract readable page content.
3. Store page content.
4. Detect duplicate or overlapping content.
5. Add page analysis UI.

---

## Phase 5: Topic Clustering

1. Normalize queries.
2. Group similar queries.
3. Validate clusters with AI.
4. Create topic cluster UI.
5. Prevent duplicate article creation.

---

## Phase 6: Content Generation

1. Generate content brief.
2. Edit brief.
3. Generate article.
4. Review article.
5. Edit article.
6. Export article.

---

## Phase 7: Images

1. Generate image prompts.
2. Optional image generation provider.
3. Store image locally.
4. Add alt text.
5. Include image in export package.

---

## Phase 8: Tracking

1. Re-import GSC data after publishing.
2. Track article URL performance.
3. Show position, impressions, clicks, and CTR over time.
4. Compare before/after performance.

---

# 26. AI Coding Agent Instructions

Build the app as a clean local-first open-source project.

Use this architecture:

```text
Backend:
FastAPI
SQLite
SQLModel or SQLAlchemy
Pydantic
Service-layer architecture

Frontend:
React
Vite
TypeScript
Tailwind
shadcn/ui
TanStack Query
```

Do not build authentication.

Do not build billing.

Do not build multi-user accounts.

Use local SQLite.

Use `.env` for sensitive local settings.

Use modular services:

```text
GSCService
CrawlerService
QueryClassifierService
OpportunityService
ClusterService
BriefService
ArticleService
ImageService
ExportService
SchedulerService
AILogService
```

Every AI operation should:

```text
accept structured input
return structured JSON where possible
save input/output to ai_logs
fail gracefully
allow retry
```

Every long-running operation should:

```text
create a job
update job progress
store errors
be visible in frontend
```

The first working version should allow this full flow:

1. User creates a project.
2. User connects Google Search Console.
3. User imports Search Console data.
4. User crawls the website.
5. User runs opportunity analysis.
6. System groups queries into topic clusters.
7. User reviews opportunities.
8. User generates a content brief.
9. User generates an article.
10. User edits and approves article.
11. User exports article with metadata and image prompt.
12. User can later track GSC performance for the article URL.

---

# 27. Definition of Done

The solution is properly working when:

1. A user can create a project.
2. A user can connect or configure Google Search Console access.
3. The app can import real query/page performance data.
4. The app can classify queries.
5. The app can detect SEO opportunities.
6. The app can group similar queries into non-duplicative topics.
7. The app can crawl existing website pages.
8. The app can decide whether to create new content or improve an existing page.
9. The app can generate a structured content brief.
10. The app can generate a complete blog article.
11. The app can generate image prompts and alt text.
12. The app can export content.
13. The app stores everything in SQLite.
14. The app can run manually.
15. The app can run scheduled jobs.
16. The app logs AI input/output.
17. The app avoids creating duplicate articles for tiny keyword variations.
18. The app explains why each opportunity was recommended.

---

# 28. Suggested Name

project names:

```text
OrganicLoop
```

It clearly explains what the tool does.
Do not let the first version become a generic content platform. The core value is the pipeline: Search Console data → opportunity → grouped topic → brief → article → export → performance tracking. Keep everything else secondary.


# END

Always end work asking the user to have a quick review of what was done OR tell what else needs to be fixed or changed. Ask a question and wait for user input, without closing the session.