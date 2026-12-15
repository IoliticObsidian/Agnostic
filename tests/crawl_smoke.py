import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
async def main():
    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        result=await crawler.arun(url="raw:<html><body><h1>Fixture heading</h1><p>agnostic-evidence-marker</p></body></html>", config=CrawlerRunConfig())
        assert result.success, result.error_message
        assert "agnostic-evidence-marker" in str(result.markdown)
if __name__ == "__main__":
    asyncio.run(main())
