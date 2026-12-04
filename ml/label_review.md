# Label review log

`ml/label_data.csv` was first labelled by the LLM (`ml/make_labels.py`), then reviewed by hand.

## Labelling rules

| Sector | Use for |
|---|---|
| Education | schools, scholarships, libraries, early-childhood learning |
| Health | healthcare, disease, nutrition and hunger, sanitation and hygiene |
| Environment | climate, pollution, waste, water conservation, green buildings |
| Rural Development | villages, farmers, rural infrastructure and livelihoods |
| Skill Development | vocational training, employability, entrepreneurship |
| Other | CSR rules and policy, philanthropy/spending reports, conclaves and awards, child protection, arts, inclusion without training |

## 1. Fixed 21 of 149 LLM labels

Row numbers are as in a spreadsheet (header = row 1). Most fixes are policy or report articles that the LLM put under the topic they mention.

| Row | Title | LLM label | Fixed label | Why |
|---|---|---|---|---|
| 14 | Making Employee Volunteering Count: TELUS Digital on Connecting People | Education | Other | employee volunteering: general CSR practice |
| 17 | How General Mills Is Putting Its 'Standing for Good' Vision into Pract | Education | Other | a company's overall CSR vision |
| 22 | India's Philanthropy Crosses ₹11,500 Crore, but 19 Donors Account for  | Education | Other | philanthropy report |
| 26 | Flipkart Foundation's Sampark 2026 Highlights Systemic Change and Gig  | Skill Development | Other | gig-worker welfare event, no training |
| 32 | Arpan Launches Eighth Child Safety Week Campaign with Vidya Balan | Health | Other | child safety / abuse prevention = child protection |
| 42 | Halder Venture Invests ₹30 Crore in InQube Technologies to Expand Agri | Environment | Rural Development | agri-tech for farmers |
| 46 | Vedanta Employs Over 60 Persons with Disabilities Across Its Businesse | Skill Development | Other | hiring persons with disabilities, no training |
| 57 | CapitaLand Selects 12 NGOs for Community Resilience Initiative 2026 | Education | Other | NGO selection for community resilience, many sectors |
| 79 | DAFL Opens Accelerator for Founders with Disabilities, Invites Applica | Other | Skill Development | entrepreneurship accelerator |
| 80 | Women in Indian Philanthropy 2026: Rohini Nilekani, Kiran Mazumdar-Sha | Education | Other | philanthropy ranking |
| 82 | Healthcare Giving Jumps 82%, Climate 86% as 45 New Donors Join India's | Health | Other | philanthropy report |
| 83 | IGBC and CAHO Partner to Promote Green Healthcare Infrastructure | Health | Environment | green building council certification |
| 89 | Mental Health, PM Internship Scheme, E-Waste Among New CSR Areas in MC | Health | Other | CSR rules (Schedule VII draft) |
| 92 | Keshav Suri Foundation Announces ₹20 Lakh Grant for Queer Filmmakers | Skill Development | Other | arts grant for filmmakers |
| 123 | Shri G. Kishan Reddy, Union Minister of Coal & Mines, Launches First-E | Health | Other | launch of a sector-wide CSR framework |
| 126 | UNFPA India | Rural Electrification Corporation Ltd. (RECL) and United | Rural Development | Other | partnership announcement, no sector stated |
| 136 | Apply Now: Child Rights and Adolescent Well-being Initiative in Odisha | Education | Other | child rights |
| 140 | 89th edition of Know India Programme for Indian Diaspora Youth (Vietna | Education | Other | Know India Programme (row 134, same programme, is Other) |
| 144 | Ministry of Steel Organises Workshop on Corporate Social Responsibilit | Rural Development | Other | general CSR workshop |
| 146 | RFPs: Collaborative Scientific Research Programme (India and France) | Environment | Other | scientific research call |
| 148 | 25+ Grant Opportunities for India in Education, Health, Youth & More | Education | Other | multi-sector grants list |

## 2. Added 50 headline-only articles (rows 151-200)

Most Google News articles only have their headline as text, but the first 149 rows were the articles with the most text, so the classifier had almost never seen a bare headline. 50 random headline-only articles (`random_state=42`) were labelled by hand. 46 of them are Other (CSR law, FCRA foreign-funding rules, spending reports, appointments): that is genuinely what these news searches return.

Not Other: Apply for Youth Entrepreneurs Challenge 2027 – India -> Skill Development; A Sample Grant Proposals On“ National Women Student Innovati -> Education; TechPioneer Grant for Technology-Driven Startups (India) -> Skill Development; Agrinnovate India facilitates ICAR partnerships with industr -> Rural Development
