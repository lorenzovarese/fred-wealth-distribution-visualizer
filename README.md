# FRED Household Wealth Distribution Visualizer

## Overview

This Python tool processes data from the Federal Reserve Economic Data (FRED) on the distribution of household wealth in the U.S. It generates stacked bar charts to visualize how different asset and liability categories are distributed across various household net worth percentiles. This helps in understanding wealth concentration and portfolio composition across the wealth spectrum.

The primary data source is the FRED table "Distribution of Household Wealth in the United States since 1989" (Release Table H.8 - Assets and Liabilities of Commercial Banks in the United States). Specifically, it uses the "Percent of group total" data.

**Link to data:** [FRED Distribution of Household Wealth](https://fred.stlouisfed.org/release/tables?rid=453&eid=813804#snid=813916)

## Features

*   Parses text data copied from the FRED website tables.
*   Generates a series of stacked bar charts, one for each major asset/liability category (e.g., "Share of Total Assets," "Share of Real Estate," "Share of Financial Assets").
*   Each stacked bar chart visualizes the percentage share of a specific asset/liability type held by distinct, non-overlapping wealth percentiles:
    *   Top 0.1% (99.9th to 100th Wealth Percentiles)
    *   99th to 99.9th Wealth Percentiles
    *   90th to 99th Wealth Percentiles
    *   50th to 90th Wealth Percentiles
    *   Bottom 50% (1st to 50th Wealth Percentiles)
*   Outputs charts as image files (e.g., PNG).
*   Configurable data input and chart output locations.

## Prerequisites

*   Python 3.8+
*   Libraries:
    *   `pandas` (for data manipulation)
    *   `matplotlib` (for plotting)
    *   `seaborn` (for enhanced plot aesthetics, optional)

## Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-username/fred-wealth-visualizer.git
    cd fred-wealth-visualizer
    ```

2.  **Create a virtual environment (recommended):**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    (You will need to create a `requirements.txt` file listing pandas, matplotlib, etc.)

## Data Preparation

1.  Navigate to the FRED data link: [FRED Distribution of Household Wealth](https://fred.stlouisfed.org/release/tables?rid=453&eid=813804#snid=813916)
2.  The data is presented in several tables (e.g., "Share of Total Assets", "Share of Nonfinancial Assets", etc.).
3.  For this tool, you need to copy the relevant sections (the main category title, the sub-categories describing wealth percentiles, the date, and the percentage values) into a single plain text file.
    *   Ensure the structure within the text file is consistent with the example provided in the initial request.
    *   Save this file (e.g., `data/fred_wealth_data_q4_2024.txt`).
    *   **Note:** The parser will be designed based on the specific format of the data you've provided. Changes in FRED's website formatting might require parser adjustments.

**Example Data Snippet (expected format in the input file):**

```
Share of Total Assets 				
	
Held by the Top 0.1% (99.9th to 100th Wealth Percentiles) 	Q4 2024 	12.4 	12.4 	12.1
	
Held by the 99th to 99.9th Wealth Percentiles 	Q4 2024 	15.6 	15.5 	15.3
	
Held by the Top 1% (99th to 100th Wealth Percentiles) 	Q4 2024 	28.00000 	27.90000 	27.40000
	
Held by the 90th to 99th Wealth Percentiles 	Q4 2024 	34.6 	34.7 	34.6
	
Held by the 50th to 90th Wealth Percentiles 	Q4 2024 	31.8 	31.8 	32.2
	
Held by the Bottom 50% (1st to 50th Wealth Percentiles) 	Q4 2024 	5.6 	5.5 	5.8
	
Share of Nonfinancial Assets 				
	
Held by the Top 0.1% (99.9th to 100th Wealth Percentiles) 	Q4 2024 	4.5 	4.5 	4.6
... (and so on for other categories)
```

## Usage

Run the main script from the command line, providing the path to your prepared data file and an optional output directory for the charts.

```bash
python main_script.py --data_file path/to/your/fred_data.txt --output_dir path/to/output_charts/
```

**Arguments:**

*   `--data_file`: (Required) Path to the input text file containing the FRED data.
*   `--output_dir`: (Optional) Directory where generated charts will be saved. Defaults to `./charts/`.
*   `--date_column_index`: (Optional) Index of the data column to use (0 for latest, 1 for previous, 2 for year-ago). Defaults to 0 (latest value).

**Example:**

```bash
python main_script.py --data_file data/fred_wealth_data_q4_2024.txt --output_dir visual_outputs/
```

This will:
1.  Read and parse `data/fred_wealth_data_q4_2024.txt`.
2.  For each major asset/liability category found (e.g., "Share of Total Assets", "Share of Real Estate"), it will generate a stacked bar chart.
3.  Each chart will show the distribution of that category across the defined wealth percentiles.
4.  The generated PNG chart files will be saved in the `visual_outputs/` directory.

## How it Works (Conceptual)

1.  **Data Parsing:** The script reads the raw text data file. It uses regular expressions or string manipulation to identify:
    *   Major asset/liability categories (e.g., "Share of Total Assets").
    *   Sub-categories defining the wealth percentiles (e.g., "Held by the Top 0.1%...").
    *   The corresponding percentage values (typically the most recent quarter's data).
    *   It specifically targets non-overlapping percentile groups for the stacks. Redundant groups like "Top 1%" are ignored if "Top 0.1%" and "99th to 99.9th" are present, as the latter provide the necessary components.
2.  **Data Structuring:** The parsed data is organized, likely into a Pandas DataFrame or a dictionary structure, mapping each major asset category to its distribution across wealth percentiles.
3.  **Chart Generation:** For each major asset/liability category:
    *   A stacked bar chart is created using Matplotlib.
    *   The bar represents 100% of the specific asset/liability type.
    *   The segments (stacks) of the bar represent the share held by each wealth percentile (e.g., Bottom 50%, 50-90th, etc.).
    *   Each chart is titled appropriately (e.g., "Distribution of Total Assets by Wealth Percentile") and includes a legend.
4.  **Output:** Charts are saved as image files to the specified output directory.

## Output

The tool will generate multiple `.png` files, one for each primary asset/liability category found in the input data. For example:

*   `Share_of_Total_Assets_Distribution.png`
*   `Share_of_Real_Estate_Distribution.png`
*   `Share_of_Financial_Assets_Distribution.png`
*   etc.

Each chart will be a stacked bar, clearly showing the proportion of that asset category held by the different wealth groups.

## Future Enhancements / To-Do

*   **FRED API Integration:** Directly fetch data from FRED using its API to avoid manual copy-pasting and improve robustness to website layout changes.
*   **Web Scraping:** As a fallback if certain tables are not easily accessible via API.
*   **Time Series Analysis:** Allow processing and visualizing data from multiple time periods to show trends.
*   **Alternative Chart Types:**
    *   Grouped bar charts for comparing absolute values (if available) or specific percentiles across asset types.
    *   Line charts for time-series trends.
*   **Interactive Charts:** Use libraries like Plotly or Bokeh for interactive visualizations.
*   **GUI:** Develop a simple graphical user interface (e.g., using Tkinter, PyQt, or a web framework like Flask/Dash).
*   **Advanced Data Transformation:** Explore options to derive asset composition *within* each wealth group (e.g., "For the Top 0.1%, what percentage of *their* total assets is Real Estate?"). This would require additional data (absolute dollar values for each asset class per wealth group) or complex assumptions.
*   **Error Handling:** More robust error handling for data parsing and file operations.
*   **Configuration File:** Allow more detailed configuration via a YAML or JSON file.

## Contributing

Contributions are welcome! Please feel free to fork the repository, make changes, and submit a pull request. For major changes, please open an issue first to discuss what you would like to change.

## License

This project is licensed under the ___ License - see the `LICENSE.md` file for details (to be created).

Additional very useful materials:
 - https://www.freecodecamp.org/news/clustering-the-top-1-asset-analysis-in-r-6c529b382b42
 - https://www.visualcapitalist.com/chart-assets-make-wealth/
