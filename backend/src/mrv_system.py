# src/mrv_system.py - Measurement, Reporting, Verification System
"""
MRV System for carbon credit verification
Ensures credibility of carbon credits through self-reporting and consistency checks
"""

import hashlib
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd


class VerificationLevel(Enum):
    GOLD = "gold"          # Highest confidence, fully verified
    SILVER = "silver"      # Moderate confidence, partially verified
    BRONZE = "bronze"      # Basic confidence, self-reported
    REJECTED = "rejected"  # Failed verification


@dataclass
class FarmerReport:
    """Self-reported data from farmer"""
    report_id: str
    farmer_id: str
    crop_name: str
    region: str
    practice_name: str
    area_ha: float
    
    # Self-reported inputs
    water_usage_m3: Optional[float] = None
    fertilizer_n_kg: Optional[float] = None
    fertilizer_p_kg: Optional[float] = None
    fertilizer_k_kg: Optional[float] = None
    pesticide_kg: Optional[float] = None
    diesel_liters: Optional[float] = None
    electricity_kwh: Optional[float] = None
    
    # Supporting documents
    supporting_docs: List[str] = field(default_factory=list)
    submitted_at: datetime = field(default_factory=datetime.now)
    
    # Verification results
    verification_level: Optional[VerificationLevel] = None
    verification_score: float = 0.0
    verification_notes: List[str] = field(default_factory=list)
    verified_at: Optional[datetime] = None
    certificate_hash: str = ""


class MRVSystem:
    """
    Measurement, Reporting, Verification system for carbon credits
    """
    
    def __init__(self, data_loader):
        """
        Initialize MRV system
        
        Args:
            data_loader: DataLoader instance with loaded data
        """
        self.loader = data_loader
        self.reports: Dict[str, FarmerReport] = {}
        self.certificates: Dict[str, Dict] = {}
        
    def create_report_form(self, farmer_id: str, crop_name: str, 
                           region: str, practice_name: str,
                           area_ha: float) -> FarmerReport:
        """
        Create a new self-reporting form for farmer
        """
        report_id = f"MRV-{farmer_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        report = FarmerReport(
            report_id=report_id,
            farmer_id=farmer_id,
            crop_name=crop_name,
            region=region,
            practice_name=practice_name,
            area_ha=area_ha
        )
        
        self.reports[report_id] = report
        return report
    
    def get_expected_inputs(self, crop_name: str, practice_name: str) -> Dict:
        """
        Get expected input values based on crop and practice norms
        Used for consistency checking
        """
        # Get input norms for crop
        crop_norms = self.loader.input_norms[
            self.loader.input_norms['Crop Name'] == crop_name
        ]
        
        # Get practice variations
        practice = self.loader.practice_variations_processed[
            self.loader.practice_variations_processed['Practice Name'] == practice_name
        ]
        
        expected = {
            'water_usage_m3': 0,
            'fertilizer_n_kg': 0,
            'fertilizer_p_kg': 0,
            'fertilizer_k_kg': 0,
            'pesticide_kg': 0,
            'diesel_liters': 0,
            'electricity_kwh': 0
        }
        
        if not crop_norms.empty:
            row = crop_norms.iloc[0]
            expected['water_usage_m3'] = row.get('Water (m³/ha)', 5000)
            expected['fertilizer_n_kg'] = row.get('N (kg/ha)', 100)
            expected['fertilizer_p_kg'] = row.get('P2O5 (kg/ha)', 50)
            expected['fertilizer_k_kg'] = row.get('K2O (kg/ha)', 30)
            expected['pesticide_kg'] = row.get('Pesticide (kg ai/ha)', 2)
            expected['diesel_liters'] = row.get('Diesel (L/ha)', 50)
            expected['electricity_kwh'] = row.get('Electricity (kWh/ha)', 400)
        
        # Apply practice multipliers
        if not practice.empty:
            p = practice.iloc[0]
            expected['water_usage_m3'] *= (1 - p.get('Water Savings (%)', 0) / 100)
            # Fertilizer reduction for organic/natural practices
            if 'organic' in practice_name.lower() or 'natural' in practice_name.lower():
                expected['fertilizer_n_kg'] *= 0.2
                expected['fertilizer_p_kg'] *= 0.2
                expected['fertilizer_k_kg'] *= 0.2
            if 'zero tillage' in practice_name.lower():
                expected['diesel_liters'] *= 0.3
        
        return expected
    
    def verify_claims(self, report_id: str) -> FarmerReport:
        """
        Verify farmer's self-reported claims against expected norms
        Returns verification score and level
        """
        report = self.reports.get(report_id)
        if not report:
            raise ValueError(f"Report {report_id} not found")
        
        expected = self.get_expected_inputs(report.crop_name, report.practice_name)
        
        # Calculate verification score
        scores = []
        notes = []
        
        # Check water usage
        if report.water_usage_m3:
            water_ratio = report.water_usage_m3 / expected['water_usage_m3']
            if 0.7 <= water_ratio <= 1.3:
                scores.append(1.0)
            elif 0.5 <= water_ratio <= 1.5:
                scores.append(0.7)
                notes.append(f"Water usage {water_ratio:.0%} of expected")
            else:
                scores.append(0.3)
                notes.append(f"Water usage significantly different ({water_ratio:.0%} of expected)")
        
        # Check fertilizer usage
        if report.fertilizer_n_kg:
            n_ratio = report.fertilizer_n_kg / expected['fertilizer_n_kg'] if expected['fertilizer_n_kg'] > 0 else 1
            if n_ratio <= 1.2:
                scores.append(1.0)
            elif n_ratio <= 1.5:
                scores.append(0.6)
                notes.append(f"Nitrogen usage {n_ratio:.0%} of expected")
            else:
                scores.append(0.2)
                notes.append(f"Excessive nitrogen usage ({n_ratio:.0%} of expected)")
        
        # Check pesticide usage
        if report.pesticide_kg:
            pest_ratio = report.pesticide_kg / expected['pesticide_kg'] if expected['pesticide_kg'] > 0 else 1
            if pest_ratio <= 1.0:
                scores.append(1.0)
            elif pest_ratio <= 1.5:
                scores.append(0.6)
                notes.append(f"Pesticide usage {pest_ratio:.0%} of expected")
            else:
                scores.append(0.2)
                notes.append(f"Excessive pesticide usage ({pest_ratio:.0%} of expected)")
        
        # Check diesel usage (carbon footprint)
        if report.diesel_liters:
            diesel_ratio = report.diesel_liters / expected['diesel_liters'] if expected['diesel_liters'] > 0 else 1
            if diesel_ratio <= 1.0:
                scores.append(1.0)
            elif diesel_ratio <= 1.3:
                scores.append(0.7)
                notes.append(f"Diesel usage {diesel_ratio:.0%} of expected")
            else:
                scores.append(0.4)
                notes.append(f"High diesel usage ({diesel_ratio:.0%} of expected)")
        
        # Calculate overall score
        if scores:
            verification_score = np.mean(scores)
        else:
            verification_score = 0.5  # Default if no data provided
        
        # Determine verification level
        if verification_score >= 0.85:
            verification_level = VerificationLevel.GOLD
            notes.append("Gold level: High confidence in reported data")
        elif verification_score >= 0.7:
            verification_level = VerificationLevel.SILVER
            notes.append("Silver level: Moderate confidence, some discrepancies")
        elif verification_score >= 0.5:
            verification_level = VerificationLevel.BRONZE
            notes.append("Bronze level: Basic verification, self-reported only")
        else:
            verification_level = VerificationLevel.REJECTED
            notes.append("Rejected: Significant discrepancies in reported data")
        
        # Update report
        report.verification_score = verification_score
        report.verification_level = verification_level
        report.verification_notes = notes
        report.verified_at = datetime.now()
        
        return report
    
    def generate_certificate(self, report_id: str, listing_id: str = None) -> Dict:
        """
        Generate carbon credit certificate after successful verification
        """
        report = self.reports.get(report_id)
        if not report:
            raise ValueError(f"Report {report_id} not found")
        
        if report.verification_level in [VerificationLevel.REJECTED, None]:
            return {'success': False, 'message': 'Report not verified or rejected'}
        
        # Calculate verified credits
        credits_info = self._calculate_verified_credits(report)
        
        # Generate certificate hash
        certificate_data = {
            'report_id': report_id,
            'farmer_id': report.farmer_id,
            'crop_name': report.crop_name,
            'region': report.region,
            'practice_name': report.practice_name,
            'area_ha': report.area_ha,
            'verified_credits_tons': credits_info['verified_credits'],
            'verification_level': report.verification_level.value,
            'verification_score': report.verification_score,
            'issue_date': datetime.now().isoformat(),
            'listing_id': listing_id
        }
        
        certificate_hash = hashlib.sha256(
            json.dumps(certificate_data, sort_keys=True).encode()
        ).hexdigest()
        
        certificate_data['certificate_hash'] = certificate_hash
        
        self.certificates[certificate_hash] = certificate_data
        
        return {
            'success': True,
            'certificate': certificate_data,
            'certificate_hash': certificate_hash,
            'qr_data': f"https://esg-carbon-verifier.com/cert/{certificate_hash}"
        }
    
    def _calculate_verified_credits(self, report) -> dict:
        """
        Calculate verified carbon credits based on verification level
        """
        from src.carbon_marketplace import CarbonMarketplace, CreditLedger
        
        # Calculate base credits directly from data loader to avoid circular import
        baseline_row = self.loader.baseline_emission[
            self.loader.baseline_emission['Crop Name'] == report.crop_name
        ]
        baseline_credits = 0
        if not baseline_row.empty:
            baseline_credits = abs(baseline_row.iloc[0].get('Carbon Credit Potential (kg CO2-eq/ha)', 0)) / 1000

        practice_row = self.loader.practice_variations_processed[
            self.loader.practice_variations_processed['Practice Name'] == report.practice_name
        ]
        sequestration = practice_row.iloc[0]['Soil Carbon Sequestration (kg CO2-eq/ha/yr)'] / 1000 if not practice_row.empty else 0

        total_credits = (baseline_credits + sequestration) * report.area_ha

        # Apply verification multiplier
        from src.mrv_system import VerificationLevel
        verification_multipliers = {
            VerificationLevel.GOLD: 1.0,
            VerificationLevel.SILVER: 0.85,
            VerificationLevel.BRONZE: 0.7,
            VerificationLevel.REJECTED: 0.0
        }
        
        multiplier = verification_multipliers.get(report.verification_level, 0.5)
        verified_credits = total_credits * multiplier
        
        return {
            'total_credits': total_credits,
            'verified_credits': verified_credits,
            'verification_multiplier': multiplier,
            'verification_level': report.verification_level.value
        }
    
    def verify_listing(self, listing) -> Dict:
        """
        Verify a marketplace listing using MRV system
        """
        # Create a report based on listing data
        report = self.create_report_form(
            farmer_id=listing.farmer_id,
            crop_name=listing.crop_name,
            region=listing.region,
            practice_name=listing.practice_name,
            area_ha=listing.area_ha
        )
        
        # In real implementation, farmer would submit actual data
        # For now, we'll simulate with expected values
        expected = self.get_expected_inputs(listing.crop_name, listing.practice_name)
        report.water_usage_m3 = expected['water_usage_m3'] * listing.area_ha
        report.fertilizer_n_kg = expected['fertilizer_n_kg'] * listing.area_ha
        report.pesticide_kg = expected['pesticide_kg'] * listing.area_ha
        report.diesel_liters = expected['diesel_liters'] * listing.area_ha
        
        # Verify
        verified_report = self.verify_claims(report.report_id)
        
        # Generate certificate
        certificate = self.generate_certificate(verified_report.report_id, listing.listing_id)
        
        return {
            'success': certificate['success'],
            'verification_level': verified_report.verification_level.value,
            'verification_score': verified_report.verification_score,
            'verification_notes': verified_report.verification_notes,
            'certificate': certificate.get('certificate'),
            'certificate_hash': certificate.get('certificate_hash')
        }


# Example usage
if __name__ == "__main__":
    from src.data_loader import DataLoader
    
    loader = DataLoader()
    loader.load_all_data().run_all_preprocessing()
    
    mrv = MRVSystem(loader)
    
    # Create report
    report = mrv.create_report_form(
        farmer_id="FARM001",
        crop_name="Rice",
        region="Punjab",
        practice_name="System of Rice Intensification (SRI)",
        area_ha=5.0
    )
    
    # Simulate farmer input
    expected = mrv.get_expected_inputs("Rice", "System of Rice Intensification (SRI)")
    report.water_usage_m3 = expected['water_usage_m3'] * 5.0 * 0.8  # 20% less water
    report.fertilizer_n_kg = expected['fertilizer_n_kg'] * 5.0 * 0.5  # 50% less fertilizer
    report.pesticide_kg = expected['pesticide_kg'] * 5.0 * 0.6  # 40% less pesticide
    
    # Verify
    verified = mrv.verify_claims(report.report_id)
    
    print(f"✓ Verification complete!")
    print(f"  Level: {verified.verification_level.value}")
    print(f"  Score: {verified.verification_score:.2f}")
    print(f"  Notes: {verified.verification_notes}")
    
    # Generate certificate
    cert = mrv.generate_certificate(report.report_id)
    if cert['success']:
        print(f"\n✓ Certificate generated!")
        print(f"  Hash: {cert['certificate_hash'][:16]}...")