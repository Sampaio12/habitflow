import csv, io, json, os, sys, tempfile, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from habitflow.errors import *
from habitflow.models import parse_date
from habitflow.service import Service
from habitflow.storage import Storage
from habitflow.stats import current_streak, longest_streak, weekly_progress, completion_rate, best_weekday, summary
from habitflow.exporters import export_csv, export_html, export_json, export_markdown, import_json
from habitflow.cli import main

TODAY = date(2026, 12, 30)  # Wednesday; week Mon 2026-12-28 .. Sun 2027-01-03

def make(tmp):
    return Service(Storage(Path(tmp)/"data.json"), today=TODAY)

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.svc = make(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()

class TestCRUD(Base):
    def test_create(self):
        h=self.svc.create("Read", target_per_week=5, category="learning"); self.assertEqual(h.name,"Read"); self.assertEqual(len(self.svc.habits),1)
    def test_create_defaults(self):
        h=self.svc.create("Meditate"); self.assertEqual(h.target_per_week,3); self.assertEqual(h.category,"general")
    def test_unique_case_insensitive(self):
        self.svc.create("Read"); 
        with self.assertRaises(DuplicateError): self.svc.create("read")
    def test_empty_name(self):
        with self.assertRaises(ValidationError): self.svc.create("  ")
    def test_long_name(self):
        with self.assertRaises(ValidationError): self.svc.create("x"*81)
    def test_long_description(self):
        with self.assertRaises(ValidationError): self.svc.create("A", description="x"*501)
    def test_target_zero(self):
        with self.assertRaises(ValidationError): self.svc.create("A", target_per_week=0)
    def test_target_eight(self):
        with self.assertRaises(ValidationError): self.svc.create("A", target_per_week=8)
    def test_target_bool_rejected(self):
        with self.assertRaises(ValidationError): self.svc.create("A", target_per_week=True)
    def test_find_not_found(self):
        with self.assertRaises(NotFoundError): self.svc.find("Nope")
    def test_find_case_insensitive(self):
        self.svc.create("Yoga"); self.assertEqual(self.svc.find("yOGA").name,"Yoga")
    def test_delete_requires_yes(self):
        self.svc.create("A")
        with self.assertRaises(ConfirmationRequiredError): self.svc.delete("A")
        self.assertEqual(len(self.svc.habits),1)
    def test_delete_confirmed(self):
        self.svc.create("A"); self.svc.delete("A", confirmed=True); self.assertEqual(len(self.svc.habits),0)
    def test_delete_twice_not_found(self):
        self.svc.create("A"); self.svc.delete("A", confirmed=True)
        with self.assertRaises(NotFoundError): self.svc.delete("A", confirmed=True)
    def test_archive_excluded_by_default(self):
        self.svc.create("A"); self.svc.archive("A"); self.assertEqual(self.svc.list_habits(),[]); self.assertEqual(len(self.svc.list_habits(True)),1)
    def test_unarchive(self):
        self.svc.create("A"); self.svc.archive("A"); self.svc.unarchive("A"); self.assertEqual(len(self.svc.list_habits()),1)
    def test_archive_idempotent(self):
        self.svc.create("A"); self.svc.archive("A"); self.svc.archive("A"); self.assertTrue(self.svc.find("A").archived)

class TestCheckin(Base):
    def setUp(self): super().setUp(); self.svc.create("Run", target_per_week=7)
    def test_checkin_today(self):
        self.svc.checkin("Run"); self.assertIn("2026-12-30", self.svc.find("Run").checkins)
    def test_checkin_past(self):
        self.svc.checkin("Run","2026-12-25"); self.assertIn("2026-12-25", self.svc.find("Run").checkins)
    def test_duplicate_checkin(self):
        self.svc.checkin("Run","2026-12-25")
        with self.assertRaises(DuplicateError): self.svc.checkin("Run","2026-12-25")
    def test_future_rejected(self):
        with self.assertRaises(ValidationError): self.svc.checkin("Run","2026-12-31")
    def test_invalid_date(self):
        with self.assertRaises(ValidationError): self.svc.checkin("Run","2026-02-29")
    def test_valid_leap_date_past(self):
        self.svc.checkin("Run","2024-02-29"); self.assertIn("2024-02-29", self.svc.find("Run").checkins)
    def test_uncheck(self):
        self.svc.checkin("Run","2026-12-29"); self.svc.uncheck("Run","2026-12-29"); self.assertEqual(self.svc.find("Run").checkins,[])
    def test_uncheck_missing(self):
        with self.assertRaises(NotFoundError): self.svc.uncheck("Run","2026-12-29")
    def test_checkin_archived_rejected(self):
        self.svc.archive("Run")
        with self.assertRaises(ValidationError): self.svc.checkin("Run")
    def test_checkin_sorted(self):
        self.svc.checkin("Run","2026-12-20"); self.svc.checkin("Run","2026-12-10"); self.assertEqual(self.svc.find("Run").checkins,["2026-12-10","2026-12-20"])
    def test_parse_date_invalid_format(self):
        with self.assertRaises(ValidationError): parse_date("30/12/2026")

class TestStreaks(Base):
    def habit_with(self, dates):
        self.svc.create("H"); h=self.svc.find("H"); h.checkins=sorted(dates); return h
    def test_current_streak_today(self):
        h=self.habit_with(["2026-12-28","2026-12-29","2026-12-30"]); self.assertEqual(current_streak(h,TODAY),3)
    def test_current_streak_yesterday_alive(self):
        h=self.habit_with(["2026-12-28","2026-12-29"]); self.assertEqual(current_streak(h,TODAY),2)
    def test_current_streak_broken(self):
        h=self.habit_with(["2026-12-20","2026-12-21"]); self.assertEqual(current_streak(h,TODAY),0)
    def test_streak_month_boundary(self):
        h=self.habit_with(["2026-11-29","2026-11-30","2026-12-01"]); self.assertEqual(longest_streak(h),3)
    def test_streak_year_boundary(self):
        h=self.habit_with(["2026-12-30","2026-12-31","2027-01-01"])
        # longest computed regardless of today
        self.assertEqual(longest_streak(h),3)
    def test_longest_picks_max(self):
        h=self.habit_with(["2026-12-01","2026-12-02","2026-12-10","2026-12-11","2026-12-12","2026-12-13"]); self.assertEqual(longest_streak(h),4)
    def test_empty_streaks(self):
        h=self.habit_with([]); self.assertEqual((current_streak(h,TODAY),longest_streak(h)),(0,0))
    def test_weekly_progress(self):
        h=self.habit_with(["2026-12-28","2026-12-30"]); h.target_per_week=4; w=weekly_progress(h,TODAY); self.assertEqual((w["done"],w["percent"],w["week_start"]),(2,50,"2026-12-28"))
    def test_weekly_excludes_last_week(self):
        h=self.habit_with(["2026-12-27"]); w=weekly_progress(h,TODAY); self.assertEqual(w["done"],0)
    def test_weekly_met(self):
        h=self.habit_with(["2026-12-28","2026-12-29","2026-12-30"]); h.target_per_week=3; self.assertTrue(weekly_progress(h,TODAY)["met"])

class TestStats(Base):
    def test_total_and_category(self):
        self.svc.create("A", category="health"); self.svc.create("B", category="health"); self.svc.checkin("A","2026-12-30"); s=summary(self.svc.list_habits(),TODAY); self.assertEqual(s["total_checkins"],1); self.assertEqual(s["by_category"]["health"]["habits"],2)
    def test_best_weekday(self):
        self.svc.create("A"); self.svc.checkin("A","2026-12-28"); self.svc.checkin("A","2026-12-21")  # both Mondays
        self.assertEqual(best_weekday(self.svc.habits)["weekday"],"Monday")
    def test_best_weekday_none(self): self.assertIsNone(best_weekday([]))
    def test_completion_rate(self):
        self.svc.create("A", target_per_week=7); h=self.svc.find("A"); h.checkins=["2026-12-30"]
        r=completion_rate(h, date(2026,12,24), date(2026,12,30)); self.assertEqual((r["expected"],r["checkins"],r["percent"]),(7,1,14))
    def test_completion_capped_100(self):
        self.svc.create("A", target_per_week=1); h=self.svc.find("A"); h.checkins=["2026-12-24","2026-12-25","2026-12-26","2026-12-27","2026-12-28","2026-12-29","2026-12-30"]
        r=completion_rate(h, date(2026,12,24), date(2026,12,30)); self.assertEqual(r["percent"],100)

class TestStorage(Base):
    def test_roundtrip_persistence(self):
        self.svc.create("Persist"); svc2=make(self.tmp.name); self.assertEqual(svc2.find("Persist").name,"Persist")
    def test_backup_created(self):
        self.svc.create("A"); self.svc.create("B"); self.assertTrue((Path(self.tmp.name)/"data.json.bak").exists())
    def test_corrupt_preserved(self):
        p=Path(self.tmp.name)/"bad.json"; p.write_text("{not json",encoding="utf-8"); orig=p.read_bytes()
        with self.assertRaises(CorruptDataError): Storage(p).load()
        self.assertEqual(p.read_bytes(),orig)
    def test_wrong_shape(self):
        p=Path(self.tmp.name)/"bad2.json"; p.write_text('{"version":1,"habits":{}}',encoding="utf-8")
        with self.assertRaises(CorruptDataError): Storage(p).load()
    def test_empty_file_corrupt(self):
        p=Path(self.tmp.name)/"empty.json"; p.write_text("",encoding="utf-8")
        with self.assertRaises(CorruptDataError): Storage(p).load()
    def test_no_tmp_left(self):
        self.svc.create("A"); self.assertEqual([x for x in Path(self.tmp.name).iterdir() if x.suffix==".tmp"],[])

class TestExportImport(Base):
    def setUp(self):
        super().setUp(); self.svc.create("=evil", description="+cmd", category="health"); self.svc.create("Read"); self.svc.checkin("Read","2026-12-30")
    def test_csv_formula_injection(self):
        out=export_csv(self.svc.habits); rows=list(csv.reader(io.StringIO(out))); names=[r[0] for r in rows[1:]]; self.assertIn("'=evil",names); descs=[r[1] for r in rows[1:]]; self.assertIn("'+cmd",descs)
    def test_csv_at_and_minus(self):
        svc=make(tempfile.mkdtemp()); svc.create("@x"); svc.create("-y"); out=export_csv(svc.habits); self.assertIn("'@x",out); self.assertIn("'-y",out)
    def test_html_escaping(self):
        svc=make(tempfile.mkdtemp()); svc.create("<script>alert(1)</script>"); out=export_html(svc.habits,TODAY); self.assertNotIn("<script>alert",out); self.assertIn("&lt;script&gt;",out)
    def test_markdown_contains(self):
        out=export_markdown(self.svc.habits,TODAY); self.assertIn("Read",out); self.assertIn("Total check-ins: 1",out)
    def test_export_import_roundtrip(self):
        text=export_json(self.svc.habits); habits=import_json(text); self.assertEqual(len(habits),2); self.assertEqual(habits[1].checkins,["2026-12-30"])
    def test_import_all_or_nothing(self):
        bad=json.dumps({"version":1,"habits":[{"id":"1","name":"Ok"},{"id":"2","name":"Bad","target_per_week":99}]})
        with self.assertRaises(ValidationError): import_json(bad)
    def test_import_invalid_json(self):
        with self.assertRaises(ValidationError): import_json("{oops")
    def test_import_duplicate_names(self):
        bad=json.dumps({"version":1,"habits":[{"id":"1","name":"Same"},{"id":"2","name":"same"}]})
        with self.assertRaises(ValidationError): import_json(bad)

class TestCLI(Base):
    def run_cli(self, *argv, env_file=None):
        f=str(Path(self.tmp.name)/"cli.json")
        return main(["--file",f,*argv])
    def test_cli_add_list_checkin_stats(self):
        self.assertEqual(self.run_cli("add","Run","--target","5"),0); self.assertEqual(self.run_cli("checkin","Run"),0)
        # today is real today for CLI unless env override; checkin without date uses real today, still success
        self.assertEqual(self.run_cli("list"),0); self.assertEqual(self.run_cli("stats"),0)
    def test_cli_domain_error_exit1(self): self.assertEqual(self.run_cli("show","Missing"),1)
    def test_cli_delete_without_yes_exit1(self):
        self.run_cli("add","A"); self.assertEqual(self.run_cli("delete","A"),1); self.assertEqual(self.run_cli("delete","A","--yes"),0)
    def test_cli_usage_error_exit2(self):
        with self.assertRaises(SystemExit) as cm: main(["--file","x","add"])  # missing name
        self.assertEqual(cm.exception.code,2)
    def test_cli_no_command_exit2(self): self.assertEqual(main([]),2)
    def test_cli_duplicate_exit1(self):
        self.run_cli("add","A"); self.assertEqual(self.run_cli("add","A"),1)
    def test_cli_export_import(self):
        self.run_cli("add","A"); out=str(Path(self.tmp.name)/"exp.json"); self.assertEqual(self.run_cli("export","--format","json","--output",out),0)
        f2=str(Path(self.tmp.name)/"cli2.json"); self.assertEqual(main(["--file",f2,"import",out]),0)

if __name__=="__main__": unittest.main()
