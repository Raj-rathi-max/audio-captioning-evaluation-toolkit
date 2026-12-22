import unittest,json,base64
from pathlib import Path
from fastapi.testclient import TestClient
from audiolens.cases import CASES,BY_ID
from audiolens.engine import normalize,tokenize,edits,evaluate,evaluate_case,benchmark
from audiolens.server import app,samples

class MetricsTests(unittest.TestCase):
    def test_exact(self):self.assertEqual(evaluate("Hello world.","HELLO WORLD")["wer"]["rate"],0)
    def test_substitution(self):self.assertEqual(evaluate("one two","one three")["wer"]["substitutions"],1)
    def test_deletion(self):self.assertEqual(evaluate("one two","one")["wer"]["deletions"],1)
    def test_insertion(self):self.assertEqual(evaluate("one two","one two three")["wer"]["insertions"],1)
    def test_empty_candidate(self):self.assertEqual(evaluate("one two","")["wer"]["rate"],1)
    def test_rate_over_one(self):self.assertGreater(evaluate("one","one two three four")["wer"]["rate"],1)
    def test_empty_reference(self):
        with self.assertRaises(ValueError):evaluate("...","text")
    def test_nfc(self):self.assertEqual(normalize("cafe\u0301"),normalize("café"))
    def test_hindi_marks(self):self.assertEqual(normalize("बैठक कल।"),"बैठक कल")
    def test_arabic(self):self.assertEqual(evaluate("تم استلام الدفعة.","تم استلام الدفعة")["cer"]["rate"],0)
    def test_accent_retained(self):self.assertGreater(evaluate("fermé","ferme")["cer"]["rate"],0)
    def test_word_edits_sum(self):
        d=edits(["a","b","c"],["a","x","y","z"],True)
        self.assertEqual(d["errors"],d["substitutions"]+d["deletions"]+d["insertions"])
    def test_char_error(self):self.assertEqual(evaluate("cat","cut")["cer"]["rate"],.333333)
    def test_gate_required(self):self.assertTrue(evaluate("pay five","pay six",["five"])["gate_triggered"])
    def test_gate_forbidden(self):self.assertEqual(evaluate("hello","hello music",[],["music"])["verdict"],"FAIL")
    def test_no_substring_gate(self):self.assertTrue(evaluate("train","training",["train"])["gate_triggered"])
    def test_f1(self):self.assertEqual(evaluate("a b","a c")["token_f1"],.5)
    def test_verdict_review(self):self.assertEqual(evaluate("the cat sat on the mat","the cat sat on a mat")["verdict"],"REVIEW")
    def test_pass(self):self.assertEqual(evaluate("one","one")["verdict"],"PASS")
    def test_case_count(self):self.assertEqual(len(CASES),30);self.assertEqual(len(BY_ID),30)
    def test_tasks_balanced(self):self.assertEqual({t:sum(c.task==t for c in CASES) for t in ("Transcription","Captioning","Translation")},{t:10 for t in ("Transcription","Captioning","Translation")})
    def test_all_expected_verdicts(self):
        for c in CASES:
            with self.subTest(case=c.id):self.assertEqual(evaluate_case(c.id)["verdict"],c.expected)
    def test_all_audio_samples(self):
        for c in CASES:
            with self.subTest(case=c.id):
                a=samples()[c.id];self.assertGreater(len(base64.b64decode(a["mp3"])),1500);self.assertEqual(len(a["metrics"]["waveform"]),88);self.assertGreater(a["metrics"]["duration"],.5)
    def test_micro_aggregate(self):
        b=benchmark();self.assertEqual(b["summary"]["expected_matches"],30);self.assertAlmostEqual(b["summary"]["wer"],sum(x["wer"]["errors"] for x in b["rows"])/sum(x["wer"]["reference_length"] for x in b["rows"]),6)
    def test_reproducible_artifact(self):self.assertEqual(json.loads((Path(__file__).parents[1]/"artifacts/benchmark.json").read_text()),benchmark())

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.client=TestClient(app)
    def test_health(self):self.assertEqual(self.client.get("/api/health").json()["audio_clips"],30)
    def test_case_catalog(self):self.assertEqual(len(self.client.get("/api/cases").json()),30)
    def test_audio(self):
        r=self.client.get("/api/audio/AL-01");self.assertEqual(r.status_code,200);self.assertEqual(r.headers["content-type"],"audio/mpeg")
    def test_bad_audio(self):self.assertEqual(self.client.get("/api/audio/invalid").status_code,404)
    def test_evaluate(self):self.assertEqual(self.client.post("/api/evaluate",json={"case_id":"AL-03","candidate":BY_ID["AL-03"].reference}).json()["verdict"],"PASS")
    def test_bad_case(self):self.assertEqual(self.client.post("/api/evaluate",json={"case_id":"invalid","candidate":"x"}).status_code,404)
    def test_custom(self):self.assertEqual(self.client.post("/api/custom",json={"reference":"बैठक कल","candidate":"बैठक कल","task":"Translation"}).json()["verdict"],"PASS")
    def test_custom_empty_ref(self):self.assertEqual(self.client.post("/api/custom",json={"reference":"...","candidate":"x"}).status_code,422)
    def test_limits(self):self.assertEqual(self.client.post("/api/custom",json={"reference":"x"*701,"candidate":"x"}).status_code,422)
    def test_benchmark(self):self.assertEqual(self.client.get("/api/benchmark").json()["summary"]["cases"],30)
    def test_home_and_assets(self):self.assertEqual(self.client.get("/").status_code,200);self.assertEqual(self.client.get("/assets/app.js").status_code,200)
if __name__=="__main__":unittest.main()
