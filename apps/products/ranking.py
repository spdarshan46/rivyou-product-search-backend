"""
Search ranking algorithm for products.

Implements a tiered ranking system based on query relevance.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from .models import Product


@dataclass
class RankedProduct:
    """
    Data class for ranked product results.
    """
    product: Product
    relevance_score: float
    rank_reason: str
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary for serialization.
        """
        return {
            'id': self.product.id,
            'product_name': self.product.product_name,
            'product_description': self.product.product_description,
            'category': self.product.category,
            'tags': self.product.tags,
            'relevance_score': self.relevance_score,
            'rank_reason': self.rank_reason
        }


class SearchRanker:
    """
    Handles product search ranking with tiered relevance scoring.
    
    Ranking Tiers:
    - Tier 1 (0.90-1.00): Category matches query
    - Tier 2 (0.60-0.89): Tags contain query
    - Tier 3 (0.20-0.59): Product name or description contains query
    """
    
    TIER_1_MIN = 0.90
    TIER_1_MAX = 1.00
    TIER_2_MIN = 0.60
    TIER_2_MAX = 0.89
    TIER_3_MIN = 0.20
    TIER_3_MAX = 0.59
    
    def __init__(self, query: str, products: List[Product]) -> None:
        """
        Initialize the ranker with query and products.
        
        Args:
            query: Search query string
            products: List of products to rank
        """
        self.query = query.lower().strip()
        self.products = products
        self.ranked_results: List[RankedProduct] = []
    
    def rank(self) -> List[RankedProduct]:
        """
        Rank products based on relevance to the query.
        
        Returns:
            List of RankedProduct objects sorted by relevance score
        """
        if not self.query or not self.products:
            return []
        
        self.ranked_results = []
        
        for product in self.products:
            score, reason = self._calculate_relevance(product)
            if score > 0:
                self.ranked_results.append(RankedProduct(product, score, reason))
        
        # Sort by relevance score descending
        self.ranked_results.sort(key=lambda x: x.relevance_score, reverse=True)
        return self.ranked_results
    
    def _calculate_relevance(self, product: Product) -> Tuple[float, str]:
        """
        Calculate relevance score for a single product.
        
        Args:
            product: Product to evaluate
            
        Returns:
            Tuple of (score, reason) for the product
        """
        # Tier 1: Category match (0.90 - 1.00)
        if self._category_matches(product):
            score = self._calculate_tier_1_score(product)
            return score, f"Category '{product.category}' matches query"
        
        # Tier 2: Tags contain query (0.60 - 0.89)
        if self._tags_contain_query(product):
            score = self._calculate_tier_2_score(product)
            matched_tags = [tag for tag in product.tags if self.query in tag.lower()]
            return score, f"Tags contain query: {', '.join(matched_tags[:3])}"
        
        # Tier 3: Name or description contains query (0.20 - 0.59)
        if self._name_or_description_contains_query(product):
            score = self._calculate_tier_3_score(product)
            if self.query in product.product_name.lower():
                return score, f"Product name contains '{self.query}'"
            else:
                return score, f"Product description contains '{self.query}'"
        
        # No match found
        return 0.0, "No relevance"
    
    def _category_matches(self, product: Product) -> bool:
        """
        Check if product category matches the query.
        
        Args:
            product: Product to check
            
        Returns:
            True if category matches query
        """
        return self.query in product.category.lower()
    
    def _tags_contain_query(self, product: Product) -> bool:
        """
        Check if any product tag contains the query.
        
        Args:
            product: Product to check
            
        Returns:
            True if any tag contains the query
        """
        if not product.tags or not isinstance(product.tags, list):
            return False
        
        for tag in product.tags:
            if tag and isinstance(tag, str) and self.query in tag.lower():
                return True
        return False
    
    def _name_or_description_contains_query(self, product: Product) -> bool:
        """
        Check if product name or description contains the query.
        
        Args:
            product: Product to check
            
        Returns:
            True if name or description contains query
        """
        return (
            self.query in product.product_name.lower() or
            self.query in product.product_description.lower()
        )
    
    def _calculate_tier_1_score(self, product: Product) -> float:
        """
        Calculate score for Tier 1 (category match).
        
        Score range: 0.90 - 1.00
        
        Args:
            product: Product to score
            
        Returns:
            Score between 0.90 and 1.00
        """
        # Base score for Tier 1
        base_score = 0.90
        
        # Bonus for exact category match (case-insensitive)
        if product.category.lower() == self.query:
            return 1.00
        
        # Bonus for category starting with query
        if product.category.lower().startswith(self.query):
            return 0.95
        
        # Bonus for word boundary match in category
        category_words = re.findall(r'\b\w+\b', product.category.lower())
        for word in category_words:
            if word == self.query:
                return 0.98
            if word.startswith(self.query) or self.query.startswith(word):
                return 0.93
        
        return base_score
    
    def _calculate_tier_2_score(self, product: Product) -> float:
        """
        Calculate score for Tier 2 (tags contain query).
        
        Score range: 0.60 - 0.89
        
        Args:
            product: Product to score
            
        Returns:
            Score between 0.60 and 0.89
        """
        base_score = 0.60
        matched_tags = []
        
        for tag in product.tags:
            if tag and isinstance(tag, str) and self.query in tag.lower():
                matched_tags.append(tag)
        
        if not matched_tags:
            return base_score
        
        # Calculate bonus based on match quality
        exact_match_bonus = 0
        for tag in matched_tags:
            if tag.lower() == self.query:
                exact_match_bonus = 0.15
                break
            elif tag.lower().startswith(self.query) or self.query.startswith(tag.lower()):
                exact_match_bonus = max(exact_match_bonus, 0.10)
        
        # Bonus for multiple tags matching
        count_bonus = min(len(matched_tags) * 0.03, 0.14)
        
        return min(base_score + exact_match_bonus + count_bonus, self.TIER_2_MAX)
    
    def _calculate_tier_3_score(self, product: Product) -> float:
        """
        Calculate score for Tier 3 (name or description contains query).
        
        Score range: 0.20 - 0.59
        
        Args:
            product: Product to score
            
        Returns:
            Score between 0.20 and 0.59
        """
        base_score = 0.20
        bonus = 0.0
        
        name = product.product_name.lower()
        description = product.product_description.lower()
        
        # Check if query appears in name
        if self.query in name:
            # Check for exact word boundary match in name
            name_words = re.findall(r'\b\w+\b', name)
            for word in name_words:
                if word == self.query:
                    bonus = max(bonus, 0.35)
                    break
                elif word.startswith(self.query) or self.query.startswith(word):
                    bonus = max(bonus, 0.20)
            
            # Bonus for earlier position in name (word order matters)
            position_bonus = 0.15 * (1 - min(name.find(self.query) / len(name), 0.9))
            bonus = max(bonus, position_bonus)
        
        # Check if query appears in description
        elif self.query in description:
            # Bonus for description matches (lower than name matches)
            description_words = re.findall(r'\b\w+\b', description)
            for word in description_words:
                if word == self.query:
                    bonus = max(bonus, 0.20)
                    break
                elif word.startswith(self.query) or self.query.startswith(word):
                    bonus = max(bonus, 0.10)
        
        # Length of query affects score (shorter queries get slight bonus)
        if len(self.query) <= 5:
            bonus += 0.05
        
        return min(base_score + bonus, self.TIER_3_MAX)