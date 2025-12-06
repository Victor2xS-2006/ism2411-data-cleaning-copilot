# this script cleans sales data

import pandas as pd
from pathlib import Path
from typing import Union, Tuple

#cleans column names
#this makes them lowercase, strips whitespace, and replaces spaces with underscores
def clean_column_name(name: str) -> str:
	"""
	Normalize a single column name: strip surrounding whitespace, lowercase,
	and replace spaces with underscores.
	"""
	return name.strip().lower().replace(' ', '_')

#handles missing values
#this makes it so that missing numeric columns are filled with their column median
def handle_missing_values(df: pd.DataFrame, cols: list = None) -> pd.DataFrame:
	"""
	Fill missing numeric columns with their column median for any columns
	specified in `cols`. If `cols` is None, defaults to `['price', 'quantity']`.
	Returns the modified DataFrame.
	"""
	if cols is None:
		cols = ['price', 'quantity']
	for col in cols:
		if col in df.columns:
			if pd.api.types.is_numeric_dtype(df[col]):
				df[col] = df[col].fillna(df[col].median())
	return df

# Locate the CSV relative to the repository root (this file is in `src/`)
PROJECT_ROOT = Path(__file__).resolve().parents[1]

#the data
#this makes it so that the data can be loaded from either an absolute path or a path relative to the project root
def load_data(path_or_relative: Union[str, Path], project_root: Path = PROJECT_ROOT) -> Tuple[pd.DataFrame, Path]:
	"""
	Load a CSV given either an absolute/pathlib Path or a repository-relative path
	(e.g. `data/raw/sales_data_raw.csv`). If the file isn't found at the given
	location, and the path points to the `data/raw` file, this will attempt a
	fallback to `data/processed/sales_data_cleaned.csv`.

	Returns (DataFrame, resolved_path).
	"""
	p = Path(path_or_relative)
	if not p.is_absolute():
		p = project_root / p

	# fallback: if raw isn't found, try processed cleaned file
	if not p.exists():
		alt = project_root / 'data' / 'processed' / 'sales_data_cleaned.csv'
		if alt.exists():
			p = alt

	if not p.exists():
		raise FileNotFoundError(f"Could not find sales CSV at {p}")

	df = pd.read_csv(p)
	return df, p

#cleans the sales data
#this makes it so that column names are cleaned, invalid rows are removed, and date columns are parsed
def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
	"""Apply `clean_column_name` to all columns and normalize some aliases."""
	df = df.copy()
	df.columns = [clean_column_name(c) for c in df.columns]
	if 'qty' in df.columns and 'quantity' not in df.columns:
		df = df.rename(columns={'qty': 'quantity'})
	return df

#removes invalid rows
#this makes it so that rows with negative price or quantity values are removed
def remove_invalid_rows(df: pd.DataFrame) -> pd.DataFrame:
	"""Remove rows with negative `price` or negative `quantity` values."""
	mask = pd.Series(True, index=df.index)
	if 'price' in df.columns:
		mask &= (pd.to_numeric(df['price'], errors='coerce') >= 0) | pd.isna(df['price'])
	if 'quantity' in df.columns:
		mask &= (pd.to_numeric(df['quantity'], errors='coerce') >= 0) | pd.isna(df['quantity'])
	return df[mask]

#parses date columns
#this makes it so that date columns are parsed and preserved in ISO format
def parse_date_columns(df: pd.DataFrame) -> pd.DataFrame:
	"""Convert any column whose name contains 'date' to datetime dtype.

	Leaves unparsable values as NaT. This ensures date columns are preserved
	and written in ISO format to the cleaned CSV.
	"""
	df = df.copy()
	date_cols = [c for c in df.columns if 'date' in c]
	for c in date_cols:
		df[c] = pd.to_datetime(df[c], errors='coerce')
	return df


if __name__ == "__main__":
	raw_path = Path('data') / 'raw' / 'sales_data_raw.csv'
	cleaned_path = Path('data') / 'processed' / 'sales_data_cleaned.csv'

	df_raw, source = load_data(raw_path)
	df = clean_column_names(df_raw)

	# Coerce numeric types so median-filling and invalid-row removal behave
	for _col in ('price', 'quantity'):
		if _col in df.columns:
			df[_col] = pd.to_numeric(df[_col], errors='coerce')

	# Strip text columns
	str_cols = df.select_dtypes(include=['object']).columns
	for col in str_cols:
		df[col] = df[col].str.strip()

	df = handle_missing_values(df, ['price', 'quantity'])
	df = remove_invalid_rows(df)

	# Parse date columns so they are preserved and written correctly
	df = parse_date_columns(df)

	# Ensure processed directory exists
	out_dir = PROJECT_ROOT / 'data' / 'processed'
	out_dir.mkdir(parents=True, exist_ok=True)

	out_path = out_dir / cleaned_path.name
	df.to_csv(out_path, index=False)
	print(f"Loaded {len(df)} rows from {source}")
	print(df.head())
	print(f"Cleaned data written to {out_path}")