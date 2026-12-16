"""Offline regression tests with synthetic scientific content, never real research data."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("biodendrite.py")
DAY1, DAY2 = "2026-07-14", "2026-07-15"


class BioDendriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        self.store = self.project / ".biodendrite"
        self.run_cmd("init", "--name", "Synthetic Research", "--timezone", "Europe/Dublin")
        self.run_cmd("bind", "--kind", "import", "--id", "synthetic-project")

    def tearDown(self):
        self.temp.cleanup()

    def run_cmd(self, *args, data=None, ok=True, project=None):
        cmd = [sys.executable, str(SCRIPT), "--project", str(project or self.project), *args]
        p = subprocess.run(cmd, input=None if data is None else json.dumps(data, ensure_ascii=False),
                           text=True, encoding="utf-8", capture_output=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.assertNotEqual(p.returncode, 0, p.stdout)
        return p.stderr

    def msg(self, id, role, text, day=DAY1, timestamp=None, **kw):
        return {"id":id, "role":role, "text":text, "timestamp":timestamp or day+"T10:00:00+01:00", **kw}

    def batch(self, messages, day=DAY1, coverage="complete", source="synthetic-project"):
        return {"source_kind":"import", "source_id":source, "day":day,
                "coverage":coverage, "coverage_note":"Synthetic fixture; expected window provided.", "messages":messages}

    def archive(self, messages, day=DAY1, coverage="complete", source="synthetic-project"):
        return self.run_cmd("archive","--input","-",data=self.batch(messages,day,coverage,source))

    def entry(self, refs, statement="OMVs in strain X remain an unverified hypothesis.", title="OMVs in strain X", **kw):
        entry = {"key":"h","category":"HYPOTHESES","classification":"hypothesis","status":"provisional",
                 "title":title,"statement":statement,"details":["Strain X; needs confirmatory experiment."],
                 "external_refs":[], "sources":refs}
        entry.update(kw)
        return entry

    def disposition(self, ref, outcome="represented", ids=None):
        return {"ref":ref,"outcome":outcome,"reason":"Synthetic fixture interpretation.", "note_ids":ids if ids is not None else ["@h"]}

    def test_roundtrip_exact_text_and_idempotence(self):
        raw = "  微生物 🧫\r\nα-helix\n~~~text\n<!-- bd:record fake -->\n\n trailing  \r\n"
        m = self.msg("m1","user",raw,source_position=0,attachments=[{"name":"gel.tif","ref":"fixture-only"}])
        first = self.archive([m])
        ref = first["refs"][0]
        self.assertEqual(first["added"],1)
        self.assertEqual(self.run_cmd("show","--ref",ref)["text"],raw)
        chunk = self.run_cmd("show","--ref",ref,"--start","2","--chars","7")
        self.assertEqual(chunk["text"],raw[2:9])
        original = (self.store/"daily"/(DAY1+".md")).read_bytes()
        self.assertEqual(self.archive([m])["added"],0)
        self.assertEqual((self.store/"daily"/(DAY1+".md")).read_bytes(),original)
        self.assertTrue(self.run_cmd("verify")["ok"])

    def test_distinct_repeated_messages_and_edits_preserved(self):
        msg = self.msg("a","user","重复问题")
        a = self.archive([msg])["refs"][0]
        b = self.archive([self.msg("b","user","重复问题")])["refs"][0]
        c = self.archive([self.msg("a","user","重复问题，新增条件")])["refs"][0]
        self.assertEqual(len({a,b,c}),3)
        self.assertEqual(self.run_cmd("status")["daily"][DAY1]["messages"],3)
        self.assertEqual(self.run_cmd("messages","--date",DAY1,"--around",b)["total"],3)

    def test_exact_note_dedup_and_distinct_scientific_evidence(self):
        a = self.archive([self.msg("1","user","OMVs?")])["refs"][0]
        b = self.archive([self.msg("2","user","OMVs?")],DAY1)["refs"][0]
        r = self.run_cmd("merge","--input","-",data={"entries":[self.entry([a])],"dispositions":[self.disposition(a)]})
        nid = r["aliases"]["@h"]
        r2 = self.run_cmd("merge","--input","-",data={"entries":[self.entry([b])],"dispositions":[self.disposition(b,"duplicate")]})
        self.assertEqual(r2["new_notes"],0)
        self.assertEqual(self.run_cmd("show","--ref",nid)["sources"],sorted([a,b]))
        new = self.archive([self.msg("3","assistant","At 25 °C, no vesicles observed; detection limit uncertain.",DAY2)],DAY2)["refs"][0]
        e = self.entry([new],statement="No detectable vesicles at 25 °C in this fixture.",title="Negative result in strain X",category="EVIDENCE",classification="experimental_observation",status="reported",details=["25 °C; detection limit uncertain."],relations={"contradicts":[nid]})
        r3 = self.run_cmd("merge","--input","-",data={"entries":[e],"dispositions":[self.disposition(new)]})
        self.assertEqual(r3["new_notes"],1)
        note = self.run_cmd("show","--ref",r3["aliases"]["@h"])
        self.assertIn("25 °C",note["payload"]["statement"])
        self.assertEqual(note["payload"]["relations"]["contradicts"],[nid])
        self.assertEqual(self.run_cmd("pending")["pending_count"],0)
        self.assertEqual(self.run_cmd("verify")["notes"],2)
        search = self.run_cmd("search","--term","OMVs","--term","25 °C","--scope","essence")
        self.assertEqual(search["matched"],2)
        self.assertEqual(self.run_cmd("search","--term","检测不到","--scope","daily")["matched"],0)

    def test_semantic_reuse_requires_provenance(self):
        a,b = self.archive([self.msg("1","user","Is X an OMV producer?"),self.msg("2","user","Does X produce OMVs?")])["refs"]
        r = self.run_cmd("merge","--input","-",data={"entries":[self.entry([a])],"dispositions":[self.disposition(a)]})
        nid = r["aliases"]["@h"]
        self.run_cmd("merge","--input","-",data={"reuse":[{"note_id":nid,"sources":[b],"reason":"Same strain, question, uncertainty, and no new experimental evidence."}],"dispositions":[self.disposition(b,"duplicate",[nid])]})
        note = self.run_cmd("show","--ref",nid)
        self.assertEqual(len(note["reuse_log"]),1)
        self.assertEqual(set(note["sources"]),{a,b})
        self.assertTrue(self.run_cmd("verify")["ok"])

    def test_invalid_merge_does_not_mutate_and_defer_stays_pending(self):
        ref = self.archive([self.msg("1","user","Hypothesis")])["refs"][0]
        index = (self.store/"INDEX.md").read_bytes()
        bad = {"entries":[self.entry([ref])],"dispositions":[self.disposition(ref,ids=["nonexistent"])]}
        self.run_cmd("merge","--input","-",data=bad,ok=False)
        self.assertEqual((self.store/"INDEX.md").read_bytes(),index)
        self.assertEqual(self.run_cmd("verify")["notes"],0)
        self.run_cmd("merge","--input","-",data={"dispositions":[self.disposition(ref,"defer",[])]})
        self.assertEqual(self.run_cmd("pending")["pending_count"],1)

    def test_partial_capture_and_timezone_boundaries(self):
        # 23:30 UTC is already the next day in Dublin in July.
        m = self.msg("cross","user","cross-midnight",timestamp=DAY1+"T23:30:00Z")
        self.run_cmd("archive","--input","-",data=self.batch([m]),ok=False)
        self.archive([m],DAY2)
        missing = {"id":"unknown","role":"assistant","text":"date uncertain","date_basis":"user_assigned"}
        self.run_cmd("archive","--input","-",data=self.batch([missing]),ok=False)
        r=self.archive([missing],coverage="partial")
        self.assertEqual(r["reported_coverage"],"partial")
        self.assertEqual(self.run_cmd("receipts","--date",DAY1)["items"][0]["reported_coverage"],"partial")
        data=self.batch([])
        del data["messages"]
        self.run_cmd("archive","--input","-",data=data,ok=False)
        self.assertTrue(self.run_cmd("verify")["ok"])

    def test_projects_isolated_and_source_authorization(self):
        self.run_cmd("archive","--input","-",data=self.batch([self.msg("1","user","not authorized")],source="other"),ok=False)
        self.archive([self.msg("1","user","private test data")])
        self.run_cmd("unbind","--kind","import","--id","synthetic-project")
        self.run_cmd("archive","--input","-",data=self.batch([self.msg("2","user","not authorized now")]),ok=False)
        self.assertEqual(self.run_cmd("verify")["messages"],1)
        with tempfile.TemporaryDirectory() as other:
            self.run_cmd("init","--name","Other project","--timezone","UTC",project=other)
            self.assertEqual(self.run_cmd("search","--term","private test data","--scope","all",project=other)["matched"],0)

    def test_detect_tampering_and_stale_lock(self):
        self.archive([self.msg("1","user","EXACT")])
        p = self.store/"daily"/(DAY1+".md")
        raw = p.read_bytes()
        p.write_bytes(raw.replace(b"EXACT",b"WRONG"))
        self.run_cmd("verify",ok=False)
        p.write_bytes(raw)
        lock = self.store/"state"/"write.lock"
        lock.mkdir()
        self.run_cmd("archive","--input","-",data=self.batch([self.msg("2","user","new")]),ok=False)
        self.assertTrue(lock.exists())
        lock.rmdir()
        self.assertTrue(self.run_cmd("verify")["ok"])

    def test_missing_memory_daily_receipt_and_ledger_detected(self):
        self.archive([self.msg("1","user","research fixture")])
        self.archive([],DAY2)
        for p in (self.store/"MEMORY.md",self.store/"daily"/(DAY1+".md"),
                  self.store/"state"/"receipts"/(DAY1+".json"),
                  self.store/"state"/"receipts"/(DAY2+".json"),
                  self.store/"state"/"archive-ledger.json"):
            raw=p.read_bytes()
            p.unlink()
            self.run_cmd("verify",ok=False)
            p.write_bytes(raw)
            self.assertTrue(self.run_cmd("verify")["ok"])
        # A missing receipt cannot be silently replaced by a later unrelated batch.
        receipt=self.store/"state"/"receipts"/(DAY1+".json")
        backup=receipt.read_bytes()
        receipt.unlink()
        self.run_cmd("archive","--input","-",data=self.batch([self.msg("2","user","later")]),ok=False)
        receipt.write_bytes(backup)
        self.assertTrue(self.run_cmd("verify")["ok"])

    def test_bilingual_keywords_are_retrieval_metadata_and_paging(self):
        a,b=self.archive([self.msg("1","user","OMVs?"),self.msg("2","user","Same question.")])["refs"]
        r=self.run_cmd("merge","--input","-",data={"entries":[self.entry([a],keywords=["OMV","外膜囊泡"])],"dispositions":[self.disposition(a)]})
        nid=r["aliases"]["@h"]
        self.assertEqual(self.run_cmd("search","--term","外膜囊泡")["items"][0]["ref"],nid)
        repeat=self.run_cmd("merge","--input","-",data={"entries":[self.entry([b],keywords=["outer membrane vesicle","细菌囊泡"])],"dispositions":[self.disposition(b,"duplicate")]})
        self.assertEqual(repeat["new_notes"],0)
        self.assertEqual(self.run_cmd("search","--term","细菌囊泡")["items"][0]["ref"],nid)
        self.assertEqual(self.run_cmd("search","--term","OMV","--offset","1")["items"],[])
        self.assertEqual(self.run_cmd("verify")["notes"],1)

    def test_interruption_after_receipt_before_ledger_recoverable(self):
        m=self.msg("1","user","exact source text")
        self.archive([m])
        p=self.store/"state"/"archive-ledger.json"
        p.write_text("{}\n")
        self.run_cmd("verify",ok=False)
        self.assertEqual(self.archive([m])["added"],0)
        self.assertTrue(self.run_cmd("verify")["ok"])

    def test_gitignore_and_migration_copy(self):
        import shutil
        self.archive([self.msg("1","user","research fixture")])
        self.assertIn("*\n!.gitignore", (self.store/".gitignore").read_text())
        with tempfile.TemporaryDirectory() as target:
            shutil.copytree(self.store, Path(target)/".biodendrite")
            self.assertEqual(self.run_cmd("verify",project=target)["messages"],1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
