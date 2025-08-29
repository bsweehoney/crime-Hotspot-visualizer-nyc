from pathlib import Path
from src.preprocess import load_and_clean

def test_load_and_clean_real():
    csv_path = Path(__file__).parent.parent / "data" / "NYPD_Arrest_Data_2023.csv"
    df = load_and_clean(str(csv_path), "ARREST_DATE", "Latitude", "Longitude", "OFNS_DESC", "ARREST_BORO")
    assert not df.empty
