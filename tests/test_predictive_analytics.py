import unittest

from src.performance_metrics import GovernanceTriggers, PerformanceMetrics, calculate_z_scores


class TestPredictiveAnalytics(unittest.TestCase):
    def test_z_score_calculation(self):
        """Test statistical z-score logic."""
        values = [10.0, 10.0, 10.0, 10.0, 10.0]
        z_scores = calculate_z_scores(values)
        self.assertEqual(z_scores, [0.0] * 5)

        values = [10.0, 12.0, 8.0, 11.0, 9.0]
        z_scores = calculate_z_scores(values)
        self.assertAlmostEqual(z_scores[0], 0.0)
        self.assertTrue(z_scores[1] > 0)
        self.assertTrue(z_scores[2] < 0)

    def test_anomaly_detection_trigger(self):
        """Test that ANOMALY_DETECTED is triggered for outliers."""
        history = [
            {"metrics": {"verify_total_seconds": 10.0}},
            {"metrics": {"verify_total_seconds": 10.1}},
            {"metrics": {"verify_total_seconds": 9.9}},
            {"metrics": {"verify_total_seconds": 10.0}},
            {"metrics": {"verify_total_seconds": 10.1}},
        ]

        # 1. Normal run
        metrics_normal = PerformanceMetrics(verify_total_seconds=10.0)
        triggers = GovernanceTriggers()
        status_normal = triggers.check_triggers(metrics_normal, history=history)
        self.assertNotIn("ANOMALY_DETECTED", status_normal["triggers_violated"])

        # 2. Outlier run (massive spike)
        metrics_anomaly = PerformanceMetrics(verify_total_seconds=40.0)
        status_anomaly = triggers.check_triggers(metrics_anomaly, history=history)

        self.assertIn("ANOMALY_DETECTED", status_anomaly["triggers_violated"])
        self.assertTrue(any("anomaly detected" in r.lower() for r in status_anomaly["recommendations"]))

    def test_predictive_budget_alert(self):
        """Test that trend analysis predicts budget exhaustion."""
        # Steep upward trend: 10, 11, 12, 13, 14
        history = [
            {"metrics": {"verify_total_seconds": 10.0}},
            {"metrics": {"verify_total_seconds": 11.0}},
            {"metrics": {"verify_total_seconds": 12.0}},
            {"metrics": {"verify_total_seconds": 13.0}},
            {"metrics": {"verify_total_seconds": 14.0}},
        ]

        # Current run is 14.5, budget is 15s
        metrics = PerformanceMetrics(verify_total_seconds=14.5)
        triggers = GovernanceTriggers(trend_slope_warning_seconds_per_run=0.1)
        status = triggers.check_triggers(metrics, history=history)

        self.assertIn("PERFORMANCE_TREND_UPWARD", status["triggers_violated"])
        self.assertIn("PREDICTIVE_BUDGET_EXCEEDED", status["triggers_violated"])
        self.assertTrue(any("Budget (15s) will be exceeded" in r for r in status["recommendations"]))


if __name__ == "__main__":
    unittest.main()
