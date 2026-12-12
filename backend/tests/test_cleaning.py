from services.pdf.cleaning import clean_text


def test_cleaning_preserves_scientific_tokens():
    raw = "The model uses H2O and 10^-3 learning rate.\n\n\n\nBERT-base remains."
    cleaned = clean_text(raw)
    assert "H2O" in cleaned
    assert "10^-3" in cleaned
    assert "BERT-base" in cleaned
    assert "\n\n\n" not in cleaned


def test_cleaning_drops_bare_page_numbers_only():
    cleaned = clean_text("Table 1 shows 12.\n12\nThe result holds.")
    assert "Table 1 shows 12." in cleaned
    assert "\n12\n" not in f"\n{cleaned}\n"
