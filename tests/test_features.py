from football_predictor.core.features import FeatureExtractor


def test_feature_extraction():
    extractor = FeatureExtractor()
    raw = {
        "home": {"team_stats": {"xg": 1.5, "xga": 0.8}},
        "away": {"team_stats": {"xg": 1.2, "xga": 1.1}},
        "weather": {"temperature_c": 25.0},
        "psychology": {"confidence": 7.0},
        "competition": "World Cup",
        "venue": "home",
    }
    features = extractor.extract(raw)
    assert features.shape[0] > 0
