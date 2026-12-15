from ats_scrapers.scrapers.greenhouse import GreenhouseScraper
scraper=GreenhouseScraper("synthetic",company_name="Synthetic Employer")
fixture={"id":123,"title":"Fixture role","absolute_url":"https://example.org/jobs/123","first_published":"2025-01-01T00:00:00Z","updated_at":"2025-02-01T00:00:00Z","location":{"name":"Fixture"}}
job=scraper._parse_job(fixture)
assert job.ats_id=="123" and job.posted_at.month==1
assert job.source_updated_at.month==2
other=scraper._parse_job(dict(fixture,id=124))
assert other.ats_id!=job.ats_id
print("PASS synthetic source identity and distinct first/updated timestamps; no live qualification")
