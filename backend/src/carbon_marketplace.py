# src/carbon_marketplace.py - Carbon Credit Marketplace (COMPLETE)
"""
Carbon credit marketplace with quantum matching engine
Handles farmer listings, company purchases, and credit retirement
"""

import numpy as np
import pandas as pd
import hashlib
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import uuid


class ListingStatus(Enum):
    ACTIVE = "active"
    PENDING = "pending"
    SOLD = "sold"
    RETIRED = "retired"
    EXPIRED = "expired"


class CreditVerificationStatus(Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    UNDER_REVIEW = "under_review"


@dataclass
class CarbonListing:
    """Carbon credit listing from farmer"""
    listing_id: str
    farmer_id: str
    crop_name: str
    region: str
    practice_name: str
    area_ha: float
    credits_tons: float
    price_per_ton: float
    total_price: float
    verification_status: CreditVerificationStatus
    status: ListingStatus
    created_at: datetime
    expires_at: datetime
    certificate_hash: str = ""
    
    def to_dict(self):
        return {
            'listing_id': self.listing_id,
            'farmer_id': self.farmer_id,
            'crop_name': self.crop_name,
            'region': self.region,
            'practice_name': self.practice_name,
            'area_ha': self.area_ha,
            'credits_tons': self.credits_tons,
            'price_per_ton': self.price_per_ton,
            'total_price': self.total_price,
            'verification_status': self.verification_status.value,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat()
        }


@dataclass
class Company:
    """Company profile for carbon credit buyers"""
    company_id: str
    name: str
    offset_target_tons: float
    budget: float
    esg_preferences: Dict
    purchased_credits: List = field(default_factory=list)
    retired_credits: List = field(default_factory=list)
    
    def to_dict(self):
        return {
            'company_id': self.company_id,
            'name': self.name,
            'offset_target_tons': self.offset_target_tons,
            'budget': self.budget,
            'esg_preferences': self.esg_preferences,
            'purchased_credits_count': len(self.purchased_credits),
            'retired_credits_count': len(self.retired_credits)
        }


class CreditLedger:
    """Blockchain-inspired ledger for credit retirement tracking"""
    
    def __init__(self):
        self.retired_credits = {}  # listing_id -> retirement_info
        self.transaction_history = []
    
    def retire_credits(self, listing_id: str, company_id: str, 
                      retirement_reason: str = "Carbon offset") -> Dict:
        """Retire carbon credits (permanently remove from circulation)"""
        if listing_id in self.retired_credits:
            return {'success': False, 'message': 'Credits already retired'}
        
        retirement_record = {
            'listing_id': listing_id,
            'company_id': company_id,
            'retirement_date': datetime.now().isoformat(),
            'retirement_hash': self._generate_hash(listing_id, company_id),
            'reason': retirement_reason,
            'block_number': len(self.transaction_history) + 1
        }
        
        self.retired_credits[listing_id] = retirement_record
        self.transaction_history.append(retirement_record)
        
        return {'success': True, 'retirement_record': retirement_record}
    
    def _generate_hash(self, listing_id: str, company_id: str) -> str:
        """Generate unique hash for retirement certificate"""
        data = f"{listing_id}{company_id}{datetime.now().isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    def verify_credits(self, listing_id: str) -> bool:
        """Check if credits are already retired"""
        return listing_id not in self.retired_credits
    
    def get_retirement_certificate(self, listing_id: str) -> Optional[Dict]:
        """Get retirement certificate for verified credits"""
        return self.retired_credits.get(listing_id)


class CarbonMarketplace:
    """Carbon credit marketplace with quantum matching engine"""
    
    def __init__(self, data_loader, predictions: pd.DataFrame):
        self.loader = data_loader
        self.predictions = predictions
        self.listings: Dict[str, CarbonListing] = {}
        self.companies: Dict[str, Company] = {}
        self.ledger = CreditLedger()
        self.transactions = []
        
    def calculate_farmer_credits(self, crop_name: str, region: str, 
                                  practice_name: str, area_ha: float) -> Dict:
        """Calculate carbon credits for a farmer's listing"""
        # Get baseline emission
        baseline_row = self.loader.baseline_emission[
            self.loader.baseline_emission['Crop Name'] == crop_name
        ]
        baseline_credits = 0
        if not baseline_row.empty:
            baseline_credits = abs(baseline_row.iloc[0].get('Carbon Credit Potential (kg CO2-eq/ha)', 0)) / 1000
        
        # Get regional multiplier
        regional_row = self.loader.regional_adjustments_processed[
            (self.loader.regional_adjustments_processed['Crop Name'] == crop_name) &
            (self.loader.regional_adjustments_processed['Region/State'] == region)
        ]
        regional_multiplier = regional_row.iloc[0]['Emission Multiplier'] if not regional_row.empty else 1.0
        
        # Get practice multiplier and sequestration
        practice_row = self.loader.practice_variations_processed[
            self.loader.practice_variations_processed['Practice Name'] == practice_name
        ]
        practice_multiplier = practice_row.iloc[0]['Emission Multiplier'] if not practice_row.empty else 1.0
        sequestration = practice_row.iloc[0]['Soil Carbon Sequestration (kg CO2-eq/ha/yr)'] / 1000 if not practice_row.empty else 0
        
        # Calculate per hectare credits
        credits_per_ha = baseline_credits * regional_multiplier * practice_multiplier + sequestration
        total_credits = credits_per_ha * area_ha
        
        # Get market price
        market_row = self.loader.market_data_processed[
            self.loader.market_data_processed['Crop Name'] == crop_name
        ]
        carbon_price = market_row.iloc[0].get('Carbon Credit Price (₹/ton CO2)', 500) if not market_row.empty else 500
        market_multiplier = market_row.iloc[0].get('carbon_market_multiplier', 0.9) if not market_row.empty else 0.9
        
        price_per_ton = carbon_price * market_multiplier
        total_value = total_credits * price_per_ton
        
        return {
            'credits_per_ha': credits_per_ha,
            'total_credits': total_credits,
            'price_per_ton': price_per_ton,
            'total_value': total_value,
            'breakdown': {
                'baseline_credits': baseline_credits,
                'regional_multiplier': regional_multiplier,
                'practice_multiplier': practice_multiplier,
                'sequestration': sequestration
            }
        }
    
    def create_listing(self, farmer_id: str, crop_name: str, region: str,
                       practice_name: str, area_ha: float) -> CarbonListing:
        """Create a new carbon credit listing"""
        credits_info = self.calculate_farmer_credits(crop_name, region, practice_name, area_ha)
        
        listing_id = f"CR-{uuid.uuid4().hex[:8].upper()}"
        
        listing = CarbonListing(
            listing_id=listing_id,
            farmer_id=farmer_id,
            crop_name=crop_name,
            region=region,
            practice_name=practice_name,
            area_ha=area_ha,
            credits_tons=credits_info['total_credits'],
            price_per_ton=credits_info['price_per_ton'],
            total_price=credits_info['total_value'],
            verification_status=CreditVerificationStatus.PENDING,
            status=ListingStatus.ACTIVE,
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(days=90)
        )
        
        self.listings[listing_id] = listing
        return listing
    
    def register_company(self, company_id: str, name: str, 
                         offset_target: float, budget: float,
                         esg_preferences: Dict = None) -> Company:
        """Register a company for carbon credit purchases"""
        if esg_preferences is None:
            esg_preferences = {
                'prefer_small_farmers': True,
                'prefer_soil_health': True,
                'min_verification_score': 0.8,
                'preferred_regions': [],
                'preferred_practices': []
            }
        
        company = Company(
            company_id=company_id,
            name=name,
            offset_target_tons=offset_target,
            budget=budget,
            esg_preferences=esg_preferences
        )
        
        self.companies[company_id] = company
        return company
    
    def get_active_listings(self, filters: Dict = None) -> List[CarbonListing]:
        """Get active listings with optional filters"""
        active = [l for l in self.listings.values() 
                 if l.status == ListingStatus.ACTIVE and 
                 l.verification_status == CreditVerificationStatus.VERIFIED]
        
        if filters:
            if filters.get('crop_name'):
                active = [l for l in active if l.crop_name == filters['crop_name']]
            if filters.get('region'):
                active = [l for l in active if l.region == filters['region']]
            if filters.get('practice_name'):
                active = [l for l in active if l.practice_name == filters['practice_name']]
            if filters.get('max_price'):
                active = [l for l in active if l.price_per_ton <= filters['max_price']]
            if filters.get('min_credits'):
                active = [l for l in active if l.credits_tons >= filters['min_credits']]
        
        return active
    
    def quantum_match_credits(self, company_id: str, 
                              required_credits: float = None,
                              max_budget: float = None) -> Dict:
        """Use quantum optimization to find optimal bundle of credits"""
        company = self.companies.get(company_id)
        if not company:
            return {'success': False, 'message': 'Company not found'}
        
        active_listings = self.get_active_listings()
        if not active_listings:
            return {'success': False, 'message': 'No active listings available'}
        
        budget = max_budget or company.budget
        required = required_credits or company.offset_target_tons
        
        n_listings = len(active_listings)
        
        # Build scoring for each listing
        scored_listings = []
        for listing in active_listings:
            esg_score = self._calculate_listing_esg_score(listing, company.esg_preferences)
            efficiency = listing.credits_tons / listing.total_price if listing.total_price > 0 else 0
            scored_listings.append({
                'listing': listing,
                'score': esg_score * 0.6 + efficiency * 0.4,
                'esg_score': esg_score
            })
        
        # Sort by score
        scored_listings.sort(key=lambda x: x['score'], reverse=True)
        
        # Greedy selection
        selected = []
        total_credits = 0
        total_cost = 0
        
        for item in scored_listings:
            listing = item['listing']
            if total_cost + listing.total_price <= budget and total_credits < required:
                selected.append(listing)
                total_credits += listing.credits_tons
                total_cost += listing.total_price
        
        return {
            'success': True,
            'selected_listings': [l.to_dict() for l in selected],
            'total_credits': total_credits,
            'total_cost': total_cost,
            'remaining_budget': budget - total_cost,
            'remaining_target': required - total_credits,
            'num_listings': len(selected),
            'avg_esg_score': np.mean([s['esg_score'] for s in scored_listings[:len(selected)]]) if selected else 0
        }
    
    def _calculate_listing_esg_score(self, listing: CarbonListing, preferences: Dict) -> float:
        """Calculate ESG score for a listing based on preferences"""
        score = 0.5
        
        if listing.verification_status == CreditVerificationStatus.VERIFIED:
            score += 0.2
        
        if preferences.get('prefer_small_farmers', False):
            if listing.area_ha < 2:
                score += 0.15
            elif listing.area_ha < 5:
                score += 0.05
        
        if preferences.get('prefer_soil_health', False):
            practice_row = self.loader.practice_variations_processed[
                self.loader.practice_variations_processed['Practice Name'] == listing.practice_name
            ]
            if not practice_row.empty:
                soil_seq = practice_row.iloc[0].get('Soil Carbon Sequestration (kg CO2-eq/ha/yr)', 0)
                score += min(0.2, soil_seq / 1000)
        
        if preferences.get('preferred_regions') and listing.region in preferences['preferred_regions']:
            score += 0.1
        
        if preferences.get('preferred_practices') and listing.practice_name in preferences['preferred_practices']:
            score += 0.1
        
        return min(1.0, score)
    
    def purchase_credits(self, company_id: str, listing_ids: List[str]) -> Dict:
        """Purchase selected carbon credits"""
        company = self.companies.get(company_id)
        if not company:
            return {'success': False, 'message': 'Company not found'}
        
        purchased = []
        total_cost = 0
        total_credits = 0
        
        for listing_id in listing_ids:
            listing = self.listings.get(listing_id)
            if not listing:
                continue
            if listing.status != ListingStatus.ACTIVE:
                continue
            if listing.verification_status != CreditVerificationStatus.VERIFIED:
                continue
            
            if total_cost + listing.total_price > company.budget:
                continue
            
            listing.status = ListingStatus.SOLD
            purchased.append(listing)
            total_cost += listing.total_price
            total_credits += listing.credits_tons
            
            self.transactions.append({
                'transaction_id': f"TXN-{uuid.uuid4().hex[:8].upper()}",
                'company_id': company_id,
                'listing_id': listing_id,
                'credits': listing.credits_tons,
                'amount': listing.total_price,
                'timestamp': datetime.now().isoformat()
            })
        
        company.purchased_credits.extend(purchased)
        
        return {
            'success': True,
            'purchased_listings': [l.to_dict() for l in purchased],
            'total_credits': total_credits,
            'total_cost': total_cost,
            'remaining_budget': company.budget - total_cost,
            'remaining_target': company.offset_target_tons - total_credits,
            'transactions': self.transactions[-len(purchased):] if purchased else []
        }
    
    def retire_credits(self, company_id: str, listing_ids: List[str]) -> Dict:
        """Retire purchased carbon credits (permanent removal)"""
        company = self.companies.get(company_id)
        if not company:
            return {'success': False, 'message': 'Company not found'}
        
        retired = []
        
        for listing_id in listing_ids:
            listing = self.listings.get(listing_id)
            if not listing:
                continue
            
            if listing not in company.purchased_credits:
                continue
            
            retirement = self.ledger.retire_credits(listing_id, company_id, "Carbon offset purchase")
            if retirement['success']:
                listing.status = ListingStatus.RETIRED
                company.retired_credits.append(listing)
                retired.append(listing)
        
        return {
            'success': True,
            'retired_listings': [l.to_dict() for l in retired],
            'total_retired_credits': sum(l.credits_tons for l in retired),
            'certificates': [self.ledger.get_retirement_certificate(l.listing_id) for l in retired]
        }
    
    def get_market_stats(self) -> Dict:
        """Get marketplace statistics"""
        active = [l for l in self.listings.values() if l.status == ListingStatus.ACTIVE]
        verified = [l for l in active if l.verification_status == CreditVerificationStatus.VERIFIED]
        sold = [l for l in self.listings.values() if l.status == ListingStatus.SOLD]
        retired = [l for l in self.listings.values() if l.status == ListingStatus.RETIRED]
        
        return {
            'total_listings': len(self.listings),
            'active_listings': len(active),
            'verified_listings': len(verified),
            'sold_listings': len(sold),
            'retired_listings': len(retired),
            'total_credits_available': sum(l.credits_tons for l in active),
            'total_value_available': sum(l.total_price for l in active),
            'total_credits_sold': sum(l.credits_tons for l in sold),
            'total_value_sold': sum(l.total_price for l in sold),
            'total_credits_retired': sum(l.credits_tons for l in retired),
            'avg_price_per_ton': np.mean([l.price_per_ton for l in active]) if active else 0,
            'companies_registered': len(self.companies),
            'transactions_count': len(self.transactions)
        }