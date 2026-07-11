from football_predictor.ml.models import ModelManager


def test_model_manager():
    manager = ModelManager()
    manager.fit(None, None, None, None)
    assert manager.is_fitted is True
