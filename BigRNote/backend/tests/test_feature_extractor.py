import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.ml.feature_extractor import FeatureExtractor


class FeatureExtractorTests(unittest.TestCase):
    def test_extract_computes_hook_strength_without_attribute_errors(self):
        extractor = FeatureExtractor()

        features = extractor.extract(
            {
                "title": "3 secrets to improve your post",
                "content": "Step 1\nStep 2\nRemember to save this checklist.",
                "images": ["a.jpg"],
                "tags": [{"reach": 10, "competition": 5, "match_score": 8}],
            }
        )

        self.assertGreater(features.hook_strength, 0.0)
        self.assertTrue(features.has_number_hook)


if __name__ == "__main__":
    unittest.main()
