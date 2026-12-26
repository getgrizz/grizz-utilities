"""A failed enrichment says whether the same domain is worth sending again.

Run: python -m unittest discover -s tests
"""
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from grizz_enrichment import grizz_client as gc  # noqa: E402


class EnrichFailedTests(unittest.TestCase):
    def _run(self, results):
        with mock.patch.object(gc, "submit", return_value={"id": "r1", "status": "FAILED"}), \
             mock.patch.object(gc, "fetch_results", return_value=results), \
             self.assertRaises(gc.EnrichFailed) as e:
            gc.enrich_detailed("k", "x.com")
        return e.exception

    def test_unfinished_request_is_retryable(self):
        e = self._run({"retry_same_input": True, "detail": "send it again"})
        self.assertEqual((e.retry_same_input, str(e), e.request_id), (True, "send it again", "r1"))

    def test_thin_data_and_older_api_are_not(self):
        for results in ({"retry_same_input": False}, {}):
            e = self._run(results)
            self.assertEqual((e.retry_same_input, str(e)), (False, gc.FAILED_COPY))

    def test_a_failed_read_keeps_every_counted_id(self):
        body = {"results": [{"id": f"r-{d}", "status": "COMPLETE", "input_domain": f"{d}.com"} for d in "abc"]}

        def results(key, rid, **k):
            if rid == "r-b":
                raise gc.requests.ConnectionError("reset")
            return {"company": {"name": rid}}
        with mock.patch.object(gc, "submit_bulk", return_value=body), mock.patch.object(gc, "fetch_results", side_effect=results):
            out = gc.enrich_bulk("k", [{"domain": f"{d}.com"} for d in "abc"])
        self.assertEqual([m["request_id"] for m in out["matched"]], ["r-a"])
        self.assertEqual([p["request_id"] for p in out["pending"]], ["r-b", "r-c"])
        self.assertIn("ConnectionError", out["pending"][0]["error"])

    def test_an_unanswered_batch_may_have_counted(self):
        for answer in (gc.requests.ReadTimeout(), mock.Mock(status_code=502)):
            with mock.patch.object(gc.requests, "post", side_effect=[answer]), self.assertRaises(gc.SubmitUnknown):
                gc.submit_bulk("k", [{"domain": "x.com"}])


if __name__ == "__main__":
    unittest.main()
