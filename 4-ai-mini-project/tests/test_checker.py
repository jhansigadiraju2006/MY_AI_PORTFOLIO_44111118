import checker


def test_load_claims_json():
    df = checker.load_claims("claims.json")
    assert len(df) == 5 and "claim_id" in df.columns


def test_complete_claim():
    df = checker.load_claims("claims.json")
    r = checker.check_claim(df.iloc[0])
    assert r["status"] == "Complete" and r["completeness_score"] == 100


def test_missing_document():
    df = checker.load_claims("claims.json")
    r = checker.check_claim(df.iloc[1])
    assert r["status"] == "Incomplete"
    assert "driving_license" in r["missing_documents"]


def test_missing_field():
    df = checker.load_claims("claims.json")
    assert "policy_number" in checker.check_claim(df.iloc[2])["missing_fields"]
    assert "description" in checker.check_claim(df.iloc[3])["missing_fields"]


def test_check_all_shape():
    df = checker.load_claims("claims.json")
    assert len(checker.check_all(df)) == len(df)
