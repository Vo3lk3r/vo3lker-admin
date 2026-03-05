from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from audience_intelligence import AudienceIntelligence
from competitor_scanner import CompetitorScanner
from content_intelligence import ContentIntelligence
from keyword_intelligence import KeywordIntelligence
from market_signals import MarketSignals
from niche_finder import NicheFinder
from opportunity_scoring import OpportunityScoring
from platform_intelligence import PlatformIntelligence
from product_intelligence import ProductIntelligence
from trend_scanner import TrendScanner


class MarketIntelligenceEngine:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.trends = TrendScanner()
        self.niches = NicheFinder()
        self.competitors = CompetitorScanner()
        self.keywords = KeywordIntelligence()
        self.products = ProductIntelligence()
        self.content = ContentIntelligence()
        self.audience = AudienceIntelligence()
        self.platforms = PlatformIntelligence()
        self.signals = MarketSignals()
        self.scoring = OpportunityScoring()
        self.logger = self._build_logger(log_file)
        self.metrics = {
            "trend_scans": 0,
            "niche_scans": 0,
            "competitor_scans": 0,
            "keyword_scans": 0,
            "product_scans": 0,
            "content_scans": 0,
            "opportunities_scored": 0,
        }

    def run_market_scan(
        self,
        trend_inputs: List[Dict[str, object]],
        niche_inputs: List[Dict[str, object]],
        competitor_inputs: List[Dict[str, object]],
        keyword_inputs: List[Dict[str, object]],
        product_inputs: List[Dict[str, object]],
        content_inputs: List[Dict[str, object]],
        audience_inputs: List[Dict[str, object]],
        platform_inputs: List[Dict[str, object]],
    ) -> Dict[str, Any]:
        trends = self.scan_trends(trend_inputs)
        niches = self.detect_niches(niche_inputs)
        competitor = self.analyze_competitors(competitor_inputs)
        keywords = self.analyze_keywords(keyword_inputs)
        products = self.find_products(product_inputs)
        viral = self.detect_viral_content(content_inputs)
        audiences = self.analyze_audiences(audience_inputs)
        platforms = self.analyze_platforms(platform_inputs)

        signal = self.signals.synthesize(
            trend=self.signals.top_or_empty(trends),
            niche=self.signals.top_or_empty(niches),
            keyword=self.signals.top_or_empty(keywords),
            product=self.signals.top_or_empty(products),
            audience=self.signals.top_or_empty(audiences),
            platform=self.signals.top_or_empty(platforms),
        )
        opportunity = self.score_opportunity(signal)

        result = {
            "trends": trends,
            "niches": niches,
            "competitors": competitor,
            "keywords": keywords,
            "products": products,
            "viral_content": viral,
            "audience": audiences,
            "platforms": platforms,
            "signal": signal,
            "opportunity": opportunity,
            "metrics": dict(self.metrics),
        }
        self.logger.info("Market scan completed with opportunity level %s", opportunity.get("opportunity_level"))
        return result

    def scan_trends(self, trend_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        self.metrics["trend_scans"] += 1
        return self.trends.scan(trend_inputs)

    def detect_niches(self, niche_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        self.metrics["niche_scans"] += 1
        return self.niches.detect(niche_inputs)

    def analyze_competitors(self, competitor_inputs: List[Dict[str, object]]) -> Dict[str, object]:
        self.metrics["competitor_scans"] += 1
        return self.competitors.analyze(competitor_inputs)

    def analyze_keywords(self, keyword_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        self.metrics["keyword_scans"] += 1
        return self.keywords.analyze(keyword_inputs)

    def find_products(self, product_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        self.metrics["product_scans"] += 1
        return self.products.find_products(product_inputs)

    def detect_viral_content(self, content_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        self.metrics["content_scans"] += 1
        return self.content.detect_viral(content_inputs)

    def analyze_audiences(self, audience_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        return self.audience.analyze(audience_inputs)

    def analyze_platforms(self, platform_inputs: List[Dict[str, object]]) -> List[Dict[str, object]]:
        return self.platforms.analyze(platform_inputs)

    def score_opportunity(self, signal: Dict[str, object]) -> Dict[str, object]:
        self.metrics["opportunities_scored"] += 1
        return self.scoring.score(signal)

    def monitor(self) -> Dict[str, Any]:
        return {"metrics": dict(self.metrics)}

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("market_intelligence.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.market_intelligence")
        logger.setLevel(logging.INFO)
        if not any(
            isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == target
            for handler in logger.handlers
        ):
            handler = logging.FileHandler(target, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False
        return logger
