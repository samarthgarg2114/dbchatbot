    """
setup_db.py — Run this ONCE to create tables and load sample data.
Usage: python setup_db.py
"""

import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     os.getenv("DB_PORT",     "5432"),
    "dbname":   os.getenv("DB_NAME",     "real_estate"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", "password"),
}

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS properties (
    id                  SERIAL PRIMARY KEY,
    project_name        VARCHAR(200) NOT NULL,
    developer           VARCHAR(100),
    builder             VARCHAR(100),
    property_type       VARCHAR(50),   -- apartment, villa, plot, etc.
    bhk                 INTEGER,
    bedrooms            INTEGER,
    bathrooms           INTEGER,
    area_sqft           NUMERIC,
    price               NUMERIC,       -- in INR
    price_per_sqft      NUMERIC,
    city                VARCHAR(100),
    location            VARCHAR(150),
    area                VARCHAR(100),
    address             TEXT,
    availability_status VARCHAR(50),   -- available, sold, upcoming
    project_status      VARCHAR(50),   -- completed, under construction
    status              VARCHAR(50),
    amenities           TEXT,          -- comma-separated list
    description         TEXT,
    total_units         INTEGER,
    available_units     INTEGER,
    possession_date     VARCHAR(50),
    created_at          TIMESTAMP DEFAULT NOW()
);
"""

SAMPLE_DATA = [
    ("Curve Residency",    "Curve Developers",  None,          "Apartment",  3, 3, 2, 1450, 7200000,  4965,  "Jaipur",  "Vaishali Nagar", "Vaishali",  "Plot 14, Vaishali Nagar, Jaipur", "Available",   "Under Construction", "Under Construction", "Swimming Pool, Gym, Parking, Clubhouse, Garden", "Premium 3BHK residences with modern amenities in the heart of Jaipur.", 120, 45, "Dec 2025"),
    ("Curve Residency",    "Curve Developers",  None,          "Apartment",  2, 2, 2, 1050, 5200000,  4952,  "Jaipur",  "Vaishali Nagar", "Vaishali",  "Plot 14, Vaishali Nagar, Jaipur", "Available",   "Under Construction", "Under Construction", "Swimming Pool, Gym, Parking, Clubhouse, Garden", "Elegant 2BHK units with open balcony and city views.",              120, 45, "Dec 2025"),
    ("Curve Residency",    "Curve Developers",  None,          "Penthouse",  4, 4, 3, 2800, 15000000, 5357,  "Jaipur",  "Vaishali Nagar", "Vaishali",  "Plot 14, Vaishali Nagar, Jaipur", "Available",   "Under Construction", "Under Construction", "Swimming Pool, Gym, Terrace Garden, Private Elevator", "Exclusive penthouses with panoramic city views.",                   120, 5,  "Dec 2025"),

    ("DLF The Arbour",     "DLF Limited",       None,          "Apartment",  4, 4, 4, 3500, 42000000, 12000, "Gurgaon", "Sector 63",      "Sector 63", "Sector 63, Golf Course Ext Road, Gurgaon", "Available", "Under Construction", "Under Construction", "Swimming Pool, Tennis Court, Gym, Spa, Concierge", "Ultra-luxury 4BHK residences by DLF.",                              256, 80, "Mar 2026"),

    ("Prestige Lakeside Habitat", "Prestige Group", None,      "Villa",      4, 4, 4, 4200, 28000000, 6667,  "Bangalore","Whitefield",    "Whitefield","Whitefield, Bangalore",           "Available",   "Completed",          "Ready to Move",  "Swimming Pool, Gym, Clubhouse, Lake View, Security", "Luxury lakeside villas in Whitefield.",                              180, 25, "Immediate"),

    ("Godrej Meridien",    "Godrej Properties", None,          "Apartment",  2, 2, 2, 1100, 9500000,  8636,  "Gurgaon", "Sector 106",     "Sector 106","Sector 106, Dwarka Expressway, Gurgaon", "Available", "Under Construction", "Under Construction", "Swimming Pool, Gym, Children Play Area, Party Hall", "2BHK premium homes on Dwarka Expressway.",                         350, 120, "Jun 2025"),
    ("Godrej Meridien",    "Godrej Properties", None,          "Apartment",  3, 3, 3, 1650, 14000000, 8485,  "Gurgaon", "Sector 106",     "Sector 106","Sector 106, Dwarka Expressway, Gurgaon", "Available", "Under Construction", "Under Construction", "Swimming Pool, Gym, Children Play Area, Party Hall", "Spacious 3BHK homes with excellent connectivity.",                  350, 80, "Jun 2025"),

    ("Sobha Dream Acres",  "Sobha Limited",     None,          "Apartment",  1, 1, 1, 595,  4800000,  8067,  "Bangalore","Panathur Road",  "Panathur",  "Panathur Road, East Bangalore",   "Available",   "Completed",          "Ready to Move",  "Swimming Pool, Gym, Jogging Track, Mini Theatre", "Affordable 1BHK in East Bangalore.",                                 6000, 500, "Immediate"),

    ("Mahindra Happinest", "Mahindra Lifespaces", None,        "Apartment",  1, 1, 1, 422,  3200000,  7583,  "Mumbai",  "Kalyan West",    "Kalyan",    "Kalyan West, Mumbai",             "Available",   "Completed",          "Ready to Move",  "Parking, Garden, Security", "Budget 1BHK in Mumbai outskirts.",                                   800, 200, "Immediate"),

    ("Lodha Palava",       "Lodha Group",       None,          "Apartment",  2, 2, 2, 790,  4200000,  5316,  "Mumbai",  "Dombivli",       "Palava City","Palava City, Dombivli, Mumbai",   "Available",   "Completed",          "Ready to Move",  "Swimming Pool, Gym, School, Hospital, Mall nearby", "Township living with world-class amenities.",                        5000, 800, "Immediate"),

    ("Vatika City",        "Vatika Group",      None,          "Plot",       None,None,None,None,     2500000, None,  "Gurgaon", "Sector 83",     "Sector 83", "Sector 83, Gurgaon",             "Available",  "Completed",          "Ready to Move",  "Security, Park, Wide Roads", "Residential plots in gated township.",                               300, 50, "Immediate"),

    ("Omaxe Royal Residency","Omaxe Ltd",       None,          "Apartment",  3, 3, 2, 1350, 5800000,  4296,  "Delhi",   "Dwarka",         "Sector 19B","Sector 19B, Dwarka, New Delhi",   "Upcoming",    "Upcoming",           "Upcoming",   "Swimming Pool, Gym, Parking, Clubhouse", "3BHK residences in Dwarka upcoming project.",                        200, 200, "Sep 2026"),

    ("Green Valley Heights","Green Homes",      None,          "Villa",      3, 3, 3, 2200, 9500000,  4318,  "Pune",    "Hadapsar",       "Hadapsar",  "Hadapsar, Pune",                  "Available",   "Completed",          "Ready to Move",  "Garden, Parking, Children Play Area, Clubhouse", "Independent villas in Pune.",                                         50, 12, "Immediate"),
]

INSERT_SQL = """
INSERT INTO properties
  (project_name, developer, builder, property_type, bhk, bedrooms, bathrooms,
   area_sqft, price, price_per_sqft, city, location, area, address,
   availability_status, project_status, status, amenities, description,
   total_units, available_units, possession_date)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
ON CONFLICT DO NOTHING;
"""

if __name__ == "__main__":
    conn = psycopg2.connect(**DB_CONFIG)
    cur  = conn.cursor()
    cur.execute(CREATE_TABLE)
    conn.commit()
    print("✅ Table created.")

    for row in SAMPLE_DATA:
        cur.execute(INSERT_SQL, row)
    conn.commit()
    print(f"✅ {len(SAMPLE_DATA)} sample rows inserted.")
    conn.close()
    print("Done. Run:  streamlit run app.py")