"""Predefined list of Indian listed companies (Nifty 50 + Sensex constituents).

This list is used to populate the company selector in the UI even before
any documents have been ingested for a given company.
"""
from __future__ import annotations

# Combined unique companies from Nifty 50 and BSE Sensex (sorted alphabetically)
NIFTY50_SENSEX_COMPANIES: list[str] = [
    "Adani Enterprises",
    "Adani Ports",
    "Apollo Hospitals",
    "Asian Paints",
    "Axis Bank",
    "Bajaj Auto",
    "Bajaj Finance",
    "Bajaj Finserv",
    "Bharti Airtel",
    "BPCL",
    "Britannia",
    "Cipla",
    "Coal India",
    "Divi's Laboratories",
    "Dr. Reddy's",
    "Eicher Motors",
    "Eternal (Zomato)",
    "Grasim Industries",
    "HCL Technologies",
    "HDFC Bank",
    "HDFC Life",
    "Hero MotoCorp",
    "Hindalco",
    "Hindustan Unilever",
    "ICICI Bank",
    "IndusInd Bank",
    "Infosys",
    "ITC",
    "Jio Financial Services",
    "JSW Steel",
    "Kotak Mahindra Bank",
    "Larsen & Toubro",
    "Mahindra & Mahindra",
    "Maruti Suzuki",
    "Nestle India",
    "NTPC",
    "ONGC",
    "Power Grid Corp",
    "Reliance Industries",
    "SBI",
    "SBI Life Insurance",
    "Shriram Finance",
    "Sun Pharma",
    "Tata Consumer Products",
    "Tata Motors",
    "Tata Steel",
    "TCS",
    "Tech Mahindra",
    "Titan Company",
    "Trent",
    "UltraTech Cement",
    "Wipro",
]


def get_all_companies(extra: list[str] | None = None) -> list[str]:
    """Return a merged, deduplicated, alphabetically sorted list of companies.

    Combines the predefined Nifty 50 / Sensex list with any extra companies
    discovered from the vector index.
    """
    base = set(NIFTY50_SENSEX_COMPANIES)
    if extra:
        base.update(extra)
    return sorted(base)
