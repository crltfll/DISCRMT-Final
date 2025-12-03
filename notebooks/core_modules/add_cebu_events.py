#!/usr/bin/env python3
"""Add Cebu-specific event modeling"""
import json
from pathlib import Path

notebook_path = Path(__file__).parent / 'data_generator.ipynb'
with open(notebook_path, 'r', encoding='utf-8') as f:
    notebook = json.load(f)

new_cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 6.4 Cebu-Specific Event Definitions"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Define Cebu-specific events\n",
            "cebu_events = []\n",
            "\n",
            "# COVID-19 Lockdown (March-May 2020)\n",
            "# 60% branch drop, 200% digital increase, government aid deposits\n",
            "cebu_events.append({\n",
            "    'event_id': 'EV001',\n",
            "    'event_name': 'COVID-19 Lockdown - Branch Reduction',\n",
            "    'start_date': '2020-03-15',\n",
            "    'end_date': '2020-05-31',\n",
            "    'impact_type': 'BRANCH_DROP',\n",
            "    'multiplier': 0.40,  # 60% drop = 40% of normal\n",
            "    'affected_branches': 'ALL',\n",
            "    'description': 'Enhanced Community Quarantine - reduced branch operations'\n",
            "})\n",
            "\n",
            "cebu_events.append({\n",
            "    'event_id': 'EV002',\n",
            "    'event_name': 'COVID-19 Lockdown - Digital Banking Surge',\n",
            "    'start_date': '2020-03-15',\n",
            "    'end_date': '2020-05-31',\n",
            "    'impact_type': 'DIGITAL_INCREASE',\n",
            "    'multiplier': 3.0,  # 200% increase = 3x normal\n",
            "    'affected_branches': 'ALL',\n",
            "    'description': 'Shift to digital banking during lockdown'\n",
            "})\n",
            "\n",
            "cebu_events.append({\n",
            "    'event_id': 'EV003',\n",
            "    'event_name': 'COVID-19 Government Aid (SAP)',\n",
            "    'start_date': '2020-04-01',\n",
            "    'end_date': '2020-05-15',\n",
            "    'impact_type': 'GOVERNMENT_AID',\n",
            "    'multiplier': 1.5,  # 50% increase in deposits\n",
            "    'affected_branches': 'ALL',\n",
            "    'description': 'Social Amelioration Program (SAP) cash aid distribution'\n",
            "})\n",
            "\n",
            "# Typhoon Odette (December 2021)\n",
            "# 300% remittance spike, 150% loan applications, disaster relief deposits\n",
            "cebu_events.append({\n",
            "    'event_id': 'EV004',\n",
            "    'event_name': 'Typhoon Odette - Remittance Spike',\n",
            "    'start_date': '2021-12-16',\n",
            "    'end_date': '2021-12-31',\n",
            "    'impact_type': 'REMITTANCE_SPIKE',\n",
            "    'multiplier': 4.0,  # 300% spike = 4x normal\n",
            "    'affected_branches': 'ALL',\n",
            "    'description': 'Emergency remittances from OFWs and relatives after typhoon'\n",
            "})\n",
            "\n",
            "cebu_events.append({\n",
            "    'event_id': 'EV005',\n",
            "    'event_name': 'Typhoon Odette - Disaster Relief',\n",
            "    'start_date': '2021-12-20',\n",
            "    'end_date': '2022-01-15',\n",
            "    'impact_type': 'GOVERNMENT_AID',\n",
            "    'multiplier': 1.8,  # 80% increase in deposits\n",
            "    'affected_branches': 'ALL',\n",
            "    'description': 'Government and NGO disaster relief fund distribution'\n",
            "})\n",
            "\n",
            "# Sinulog Festival (January yearly)\n",
            "# 20% retail transaction increase\n",
            "for year in range(2020, 2026):\n",
            "    # Sinulog is typically 3rd Sunday of January, but we'll use mid-January\n",
            "    cebu_events.append({\n",
            "        'event_id': f'EV_SINULOG_{year}',\n",
            "        'event_name': f'Sinulog Festival {year}',\n",
            "        'start_date': f'{year}-01-15',\n",
            "        'end_date': f'{year}-01-20',\n",
            "        'impact_type': 'RETAIL_INCREASE',\n",
            "        'multiplier': 1.20,  # 20% increase\n",
            "        'affected_branches': 'ALL',\n",
            "        'description': 'Annual Sinulog Festival - increased retail spending'\n",
            "    })\n",
            "\n",
            "# Harvest Seasons (April-May, October-November)\n",
            "# 50% agricultural activity increase\n",
            "for year in range(2020, 2026):\n",
            "    # Spring harvest (April-May)\n",
            "    cebu_events.append({\n",
            "        'event_id': f'EV_HARVEST_SPRING_{year}',\n",
            "        'event_name': f'Spring Harvest Season {year}',\n",
            "        'start_date': f'{year}-04-01',\n",
            "        'end_date': f'{year}-05-31',\n",
            "        'impact_type': 'AGRICULTURAL_INCREASE',\n",
            "        'multiplier': 1.50,  # 50% increase\n",
            "        'affected_branches': 'ALL',\n",
            "        'description': 'Spring harvest season - increased agricultural deposits'\n",
            "    })\n",
            "    \n",
            "    # Fall harvest (October-November)\n",
            "    cebu_events.append({\n",
            "        'event_id': f'EV_HARVEST_FALL_{year}',\n",
            "        'event_name': f'Fall Harvest Season {year}',\n",
            "        'start_date': f'{year}-10-01',\n",
            "        'end_date': f'{year}-11-30',\n",
            "        'impact_type': 'AGRICULTURAL_INCREASE',\n",
            "        'multiplier': 1.50,  # 50% increase\n",
            "        'affected_branches': 'ALL',\n",
            "        'description': 'Fall harvest season - increased agricultural deposits'\n",
            "    })\n",
            "\n",
            "# Create events DataFrame\n",
            "events_df = pd.DataFrame(cebu_events)\n",
            "\n",
            "print(f\"Created {len(events_df)} Cebu-specific events:\")\n",
            "print(f\"\\nEvent categories:\")\n",
            "print(f\"  - COVID-19 related: 3 events\")\n",
            "print(f\"  - Typhoon Odette: 2 events\")\n",
            "print(f\"  - Sinulog Festival: {len([e for e in cebu_events if 'SINULOG' in e['event_id']])} events (yearly)\")\n",
            "print(f\"  - Harvest Seasons: {len([e for e in cebu_events if 'HARVEST' in e['event_id']])} events (bi-yearly)\")\n",
            "\n",
            "print(f\"\\nSample events:\")\n",
            "print(events_df[['event_name', 'start_date', 'end_date', 'impact_type', 'multiplier']].head(10).to_string(index=False))"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Save events to CSV\n",
            "events_df.to_csv(OUTPUT_FILES['events'], index=False)\n",
            "print(f\"\\n✓ Saved {len(events_df)} events to {OUTPUT_FILES['events']}\")"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Create EventModulator instance\n",
            "event_modulator = EventModulator(events_df)\n",
            "\n",
            "# Display event summary\n",
            "print(\"\\n\" + event_modulator.get_event_summary())"
        ]
    }
]

notebook['cells'].extend(new_cells)

with open(notebook_path, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1)

print("✓ Added Cebu-specific event modeling")
