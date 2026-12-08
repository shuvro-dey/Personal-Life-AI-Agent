#!/usr/bin/env python3
"""Standalone test for the finance v2 module (Category 4).
Copies app/ to /tmp, starts a fresh server, exercises every route + AI intents.
Stdlib only. Prints PASS n/n, exits non-zero on failure.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error

PORT = 18081
BASE = "http://127.0.0.1:%d" % PORT
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DST = "/tmp/v2test_finance"
MONTH = time.strftime("%Y-%m")
TODAY = time.strftime("%Y-%m-%d")

passed = 0
failed = 0
checks = []


def check(name, cond, extra=""):
    global passed, failed
    checks.append(name)
    if cond:
        passed += 1
        print("PASS %s" % name)
    else:
        failed += 1
        print("FAIL %s %s" % (name, extra))


class Client:
    def __init__(self):
        self.cookies = ""
        self.csrf = None

    def req(self, path, method="GET", body=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if self.cookies:
            r.add_header("Cookie", self.cookies)
        if self.csrf and method != "GET":
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                if resp.headers.get("Set-Cookie"):
                    self.cookies = resp.headers.get("Set-Cookie").split(";")[0]
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def register_login(self, name, email):
        s, d = self.req("/api/auth/register", "POST",
                        {"name": name, "email": email, "password": "password123", "lang": "en"})
        assert s == 201, (s, d)
        s, d = self.req("/api/auth/login", "POST", {"email": email, "password": "password123"})
        assert s == 200, (s, d)
        s, d = self.req("/api/csrf")
        assert s == 200 and d.get("csrf_token"), (s, d)
        self.csrf = d["csrf_token"]
        return d


def main():
    global failed
    if os.path.exists(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__"))
    dbpath = os.path.join(DST, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    errlog = open("/tmp/v2test_finance_server.log", "wb")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=DST, env=env,
                            stdout=subprocess.DEVNULL, stderr=errlog)
    try:
        for _ in range(50):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        else:
            print("FAIL server did not start")
            return 1

        anon = Client()
        s, d = anon.req("/api/v2/finance/budgets")
        check("unauth budgets 401", s == 401, str(s))

        u = Client()
        u.register_login("Fin Tester", "fin@test.example")
        s, d = u.req("/api/v2")
        check("manifest lists finance", s == 200 and any(m["slug"] == "finance" for m in d.get("modules", [])), str(d)[:200])
        check("manifest finance features", any(m["slug"] == "finance" and 77 in m.get("features", []) and 100 in m.get("features", []) for m in d.get("modules", [])), "")

        # v1 expense first, so budget spent is computed from real data
        s, d = u.req("/api/expenses", "POST", {"title": "Lunch", "amount": 1200, "category": "food"})
        check("v1 expense create", s in (200, 201), str(d)[:200])

        # budgets
        s, d = u.req("/api/v2/finance/budgets", "POST", {"category": "food", "month": MONTH, "limit_amount": 5000})
        check("budget create 201", s == 201 and d.get("item", {}).get("category") == "food", str(d)[:200])
        bid = d["item"]["id"]
        s, d = u.req("/api/v2/finance/budgets?month=" + MONTH)
        it = (d.get("items") or [{}])[0]
        check("budget spent from real expenses", s == 200 and it.get("spent") == 1200 and it.get("remaining") == 3800, str(d)[:300])
        s, d = u.req("/api/v2/finance/budgets/" + str(bid), "PUT", {"limit_amount": 6000})
        check("budget update", s == 200 and d["item"]["limit_amount"] == 6000, str(d)[:200])
        s, d = u.req("/api/v2/finance/budgets", "POST", {"category": "nope", "month": MONTH, "limit_amount": 100})
        check("budget bad category 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/budgets", "POST", {"category": "food", "month": MONTH, "limit_amount": -5})
        check("budget negative amount 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/budgets?month=2026-13")
        check("summary bad month 400", s == 400, str(s))

        # summary + report
        s, d = u.req("/api/v2/finance/summary?month=" + MONTH)
        check("summary totals", s == 200 and d.get("expense_total") == 1200 and d.get("by_category"), str(d)[:300])
        s, d = u.req("/api/v2/finance/report?month=" + MONTH)
        check("report expense total", s == 200 and d.get("expense_total") == 1200 and d.get("balance") == -1200, str(d)[:300])


        # income (salary)
        s, d = u.req("/api/v2/finance/incomes", "POST", {"title": "Salary", "amount": 50000, "source": "salary", "received_date": TODAY})
        check("income create", s == 201, str(d)[:200])
        inc_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/report?month=" + MONTH)
        check("report income vs expense", s == 200 and d.get("income_total") == 50000 and d.get("balance") == 48800, str(d)[:300])
        s, d = u.req("/api/v2/finance/incomes", "POST", {"title": "Bad", "amount": 0, "source": "salary", "received_date": TODAY})
        check("income zero amount 400", s == 400, str(s))

        # bills (linked to v1 reminders)
        s, d = u.req("/api/v2/finance/bills", "POST", {"title": "Electricity bill", "amount": 1500, "due_date": TODAY, "method": "bkash"})
        check("bill create", s == 201 and d["item"].get("reminder_id"), str(d)[:200])
        bill_id = d["item"]["id"]
        s, d = u.req("/api/reminders")
        check("bill created v1 reminder", s == 200 and any("Electricity bill" in (r.get("title") or "") for r in d.get("reminders", d if isinstance(d, list) else [])), str(d)[:300])
        s, d = u.req("/api/v2/finance/bills/" + str(bill_id), "PUT", {"amount": 1600})
        check("bill update", s == 200 and d["item"]["amount"] == 1600, str(d)[:200])
        s, d = u.req("/api/v2/finance/bills/" + str(bill_id) + "/paid", "POST", {})
        check("bill mark paid", s == 200 and d["item"]["paid"] == 1, str(d)[:200])
        s, d = u.req("/api/v2/finance/bills", "POST", {"title": "x", "amount": 1e10, "due_date": TODAY})
        check("bill huge amount 400", s == 400, str(s))

        # payment records (record only)
        s, d = u.req("/api/v2/finance/payments", "POST", {"title": "Shop payment", "amount": 800, "method": "bkash", "paid_date": TODAY, "reference": "TRX123"})
        check("payment record create", s == 201 and d["item"]["method"] == "bkash", str(d)[:200])
        pay_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/payments")
        check("payment list", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = u.req("/api/v2/finance/payments/" + str(pay_id), "DELETE")
        check("payment delete", s == 200 and d.get("deleted"), str(d)[:200])

        # savings
        s, d = u.req("/api/v2/finance/savings", "POST", {"title": "New phone", "target_amount": 20000, "saved_amount": 5000})
        check("savings create", s == 201, str(d)[:200])
        sav_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/savings/" + str(sav_id) + "/add", "POST", {"amount": 5000})
        check("savings add", s == 200 and d["item"]["saved_amount"] == 10000, str(d)[:200])
        s, d = u.req("/api/v2/finance/savings")
        check("savings progress 0.5", s == 200 and d["items"][0].get("progress") == 0.5, str(d)[:200])
        s, d = u.req("/api/v2/finance/savings/" + str(sav_id), "PUT", {"target_amount": 40000})
        check("savings update", s == 200 and d["item"]["target_amount"] == 40000, str(d)[:200])

        # splits
        s, d = u.req("/api/v2/finance/splits", "POST", {"title": "Dinner", "total_amount": 900, "people": ["Rana", "Mim", "Sakib"]})
        check("split create 3x300", s == 201 and len(d["item"]["members"]) == 3 and all(m["share_amount"] == 300 for m in d["item"]["members"]), str(d)[:300])
        split_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/splits/" + str(split_id))
        check("split get", s == 200 and d["item"]["total_amount"] == 900, str(d)[:200])
        s, d = u.req("/api/v2/finance/splits/" + str(split_id) + "/members", "POST", {"name": "Nila"})
        check("split add member 4x225", s == 200 and len(d["item"]["members"]) == 4 and all(m["share_amount"] == 225 for m in d["item"]["members"]), str(d)[:300])
        mid = d["item"]["members"][0]["id"]
        s, d = u.req("/api/v2/finance/splits/" + str(split_id) + "/members/" + str(mid) + "/paid", "POST", {})
        check("split member paid", s == 200 and d["item"]["members"][0]["paid"] == 1, str(d)[:200])
        s, d = u.req("/api/v2/finance/splits/" + str(split_id) + "/members/" + str(mid), "DELETE")
        check("split member delete re-splits 300", s == 200 and len(d["item"]["members"]) == 3 and all(m["share_amount"] == 300 for m in d["item"]["members"]), str(d)[:300])
        s, d = u.req("/api/v2/finance/splits", "POST", {"title": "x", "total_amount": 100, "people": []})
        check("split empty people 400", s == 400, str(s))

        # AI intents via /api/ai/chat (v2 intents wired by coordinator)
        s, d = u.req("/api/ai/chat", "POST", {"message": "budget status"})
        check("ai budget status", s == 200 and "food" in (d.get("reply") or "").lower(), str(d)[:300])
        s, d = u.req("/api/ai/chat", "POST", {"message": "Add gas bill 900 taka"})
        pv = d.get("preview") or {}
        check("ai bill add preview", s == 200 and pv.get("kind") == "finance_bill_add" and pv.get("token"), str(d)[:300])
        if pv.get("token"):
            s, d = u.req("/api/ai/approve", "POST", {"token": pv["token"]})
            check("ai bill approve executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = u.req("/api/v2/finance/bills")
            check("ai bill present after approve", s == 200 and any(b["title"] == "gas" for b in d.get("items", [])), str(d)[:300])

        # other-user access + not found
        u2 = Client()
        u2.register_login("Other User", "fin2@test.example")
        s, d = u2.req("/api/v2/finance/bills/" + str(bill_id))
        check("other user bill 403/404", s in (403, 404), str(s))
        s, d = u2.req("/api/v2/finance/bills/" + str(bill_id), "DELETE")
        check("other user bill delete 403/404", s in (403, 404), str(s))
        s, d = u.req("/api/v2/finance/bills/999999", "PUT", {"amount": 10})
        check("missing bill 404", s == 404, str(s))

        # cleanup deletes
        s, d = u.req("/api/v2/finance/savings/" + str(sav_id), "DELETE")
        check("savings delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/finance/splits/" + str(split_id), "DELETE")
        check("split delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/finance/bills/" + str(bill_id), "DELETE")
        check("bill delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/finance/incomes/" + str(inc_id), "DELETE")
        check("income delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/finance/budgets/" + str(bid), "DELETE")
        check("budget delete", s == 200, str(d)[:100])


        # ---------------- v3: finance ----------------
        s, d = u.req("/api/v2")
        check("manifest finance v3 features", s == 200 and any(
            m["slug"] == "finance" and all(x in m.get("features", []) for x in (80, 81, 83, 86, 88, 92, 95, 97, 99))
            for m in d.get("modules", [])), str(d)[:200])

        # 80 loans: remaining defaults to total; pay in parts; auto-schedule job
        s, d = u.req("/api/v2/finance/loans", "POST", {"title": "Bike loan", "lender": "Bank", "total_amount": 120000, "monthly_emi": 10000, "next_due": "2030-06-15"})
        check("loan create", s == 201 and d["item"]["remaining_amount"] == 120000, str(d)[:200])
        loan_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/scheduled")
        check("loan auto-scheduled reminder", s == 200 and any(
            j.get("kind") == "finance_loan_due" for j in d.get("items", [])), str(d)[:300])
        s, d = u.req("/api/v2/finance/loans/%d/pay" % loan_id, "POST", {"amount": 10000})
        check("loan pay partial", s == 200 and d["item"]["remaining_amount"] == 110000, str(d)[:200])
        s, d = u.req("/api/v2/finance/loans/%d/pay" % loan_id, "POST", {"amount": 110000})
        check("loan pay in full -> paid", s == 200 and d["item"]["status"] == "paid" and d["item"]["remaining_amount"] == 0, str(d)[:200])
        s, d = u.req("/api/v2/finance/loans/%d/pay" % loan_id, "POST", {"amount": -5})
        check("loan pay negative 400", s == 400, str(s))
        s, d = u2.req("/api/v2/finance/loans/%d" % loan_id)
        check("other user loan 403/404", s in (403, 404), str(s))

        # 81 cards + transactions + 97 suspicious scan
        s, d = u.req("/api/v2/finance/cards", "POST", {"name": "Visa", "last4": "1234", "credit_limit": 100000, "bill_amount": 5000, "due_date": "2030-01-10", "alert_threshold": 20000})
        check("card create", s == 201, str(d)[:200])
        card_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/cards/%d/card-transactions" % card_id, "POST", {"merchant": "Unknown Shop", "amount": 25000, "txn_date": TODAY})
        check("card txn create", s == 201, str(d)[:200])
        txn_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/cards/%d/card-transactions" % card_id, "POST", {"merchant": "Grocery", "amount": 500, "txn_date": TODAY})
        check("card txn small create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/alerts-scan")
        check("alerts scan flags big txn", s == 200 and len(d.get("flagged_transactions", [])) == 1, str(d)[:300])
        s, d = u.req("/api/v2/finance/cards/%d/card-transactions/%d" % (card_id, txn_id), "DELETE")
        check("card txn delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/finance/alerts-scan")
        check("alerts scan clean after delete", s == 200 and len(d.get("flagged_transactions", [])) == 0, str(d)[:300])

        # 81 card SMS: parse bill -> approve -> card + bill + reminder; txn -> logged
        s, d = u.req("/api/v2/finance/cards/sms-parse", "POST", {"text": "Your Visa card ending 1234: bill Tk 7,500 due on 20 Dec 2030. Minimum due Tk 1,000."})
        check("card sms parse bill", s == 200 and d["parsed"]["kind"] == "bill" and d["parsed"]["amount"] == 7500 and d["parsed"]["due_date"] == "2030-12-20" and d["parsed"]["last4"] == "1234" and d.get("matched_card", {}).get("id") == card_id, str(d)[:400])
        s, d = u.req("/api/v2/finance/cards/sms-apply", "POST", {"text": "Your Visa card ending 1234: bill Tk 7,500 due on 20 Dec 2030. Minimum due Tk 1,000."})
        check("card sms apply bill updates card + bill", s == 201 and d.get("kind") == "bill" and d["card"]["bill_amount"] == 7500 and d["card"]["due_date"] == "2030-12-20" and d.get("bill_id"), str(d)[:300])
        card_bill_id = d.get("bill_id")
        s, d = u.req("/api/v2/finance/bills")
        check("card bill listed with reminder", s == 200 and any(b["id"] == card_bill_id and b["title"].startswith("Card bill") and b["reminder_id"] for b in d.get("items", [])), str(d)[:300])
        s, d = u.req("/api/v2/finance/cards/sms-parse", "POST", {"text": "Visa card ending 1234: Tk 850 spent at Grocery Shop. TrxID ABC123."})
        check("card sms parse transaction", s == 200 and d["parsed"]["kind"] == "transaction" and d["parsed"]["amount"] == 850, str(d)[:300])
        s, d = u.req("/api/v2/finance/cards/sms-apply", "POST", {"text": "Visa card ending 1234: Tk 850 spent at Grocery Shop. TrxID ABC123."})
        check("card sms apply transaction logged", s == 201 and d.get("kind") == "transaction" and d["transaction"]["amount"] == 850, str(d)[:300])
        s, d = u.req("/api/v2/finance/cards/sms-apply", "POST", {"text": "Visa card ending 9999: Tk 100 spent at Shop."})
        check("card sms unknown card txn -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/cards/sms-parse", "POST", {"text": "Your card statement is ready."})
        check("card sms no amount -> 400", s == 400, str(s))

        # 82 orders + summary
        s, d = u.req("/api/v2/finance/orders", "POST", {"store": "Daraz", "item": "Shoes", "amount": 2500, "status": "delivered", "order_date": TODAY})
        check("order create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/orders-summary?month=" + MONTH)
        check("orders summary", s == 200 and d.get("total") == 2500, str(d)[:200])

        # 83 lend + settle + draft (draft only, never sent)
        s, d = u.req("/api/v2/finance/lend", "POST", {"person": "Rana", "direction": "lent", "amount": 5000, "due_date": TODAY})
        check("lend create", s == 201 and d["item"]["outstanding"] == 5000, str(d)[:200])
        lend_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/lend/%d/draft" % lend_id, "POST", {})
        check("lend draft text", s == 200 and "Rana" in d.get("draft_en", "") and "never sends" in d.get("note_en", ""), str(d)[:200])
        s, d = u.req("/api/v2/finance/lend/%d/settle" % lend_id, "POST", {"amount": 2000})
        check("lend partial settle", s == 200 and d["item"]["outstanding"] == 3000 and d["item"]["settled"] == 0, str(d)[:200])
        s, d = u.req("/api/v2/finance/lend/%d/settle" % lend_id, "POST", {})
        check("lend full settle", s == 200 and d["item"]["settled"] == 1, str(d)[:200])

        # 85 tax + estimate draft
        s, d = u.req("/api/v2/finance/tax", "POST", {"title": "Income tax return", "tax_year": 2026, "due_date": "2030-09-30"})
        check("tax item create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/tax-estimate", "POST", {"income": 600000, "deductions": 100000})
        check("tax estimate draft", s == 200 and d.get("taxable_income_draft") == 500000, str(d)[:200])

        # 86 investments (maturity reminder auto-scheduled)
        s, d = u.req("/api/v2/finance/investments", "POST", {"name": "DPS", "kind": "dps", "monthly_amount": 5000, "maturity_date": "2030-01-01", "expected_profit": 50000})
        check("investment create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/scheduled")
        check("investment maturity scheduled", s == 200 and any(
            j.get("kind") == "finance_investment_maturing" for j in d.get("items", [])), str(d)[:200])

        # 87 remittance
        s, d = u.req("/api/v2/finance/remittance", "POST", {"sender": "Brother (Dubai)", "channel": "bank", "amount": 50000, "received_date": TODAY, "alloc_bills": 20000, "alloc_savings": 15000, "alloc_market": 15000})
        check("remittance create", s == 201, str(d)[:200])

        # 88 trips + expenses + 80% report (rate is user-entered)
        s, d = u.req("/api/v2/finance/trips", "POST", {"name": "Cox's Bazar", "currency": "BDT", "rate": 1, "budget": 10000})
        check("trip create", s == 201, str(d)[:200])
        trip_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/trips/%d/trip-expenses" % trip_id, "POST", {"title": "Hotel", "amount": 8500, "expense_date": TODAY})
        check("trip expense create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/trips/%d/report" % trip_id)
        check("trip report over 80pct", s == 200 and d.get("pct_used") == 85.0 and d.get("over_80") is True, str(d)[:300])

        # 88 currency convert + trip plan (daily limit) + start-tracking
        s, d = u.req("/api/v2/finance/currency/convert?amount=100&from=USD&to=BDT&rate=122.5")
        check("currency convert user rate", s == 200 and d.get("converted") == 12250.0 and d.get("rate") == 122.5, str(d)[:300])
        s, d = u.req("/api/v2/finance/currency/convert?amount=12250&from=BDT&to=USD&rate=122.5")
        check("currency convert BDT to USD", s == 200 and d.get("converted") == 100.0, str(d)[:300])
        s, d = u.req("/api/v2/finance/currency/convert?amount=100&from=USD&to=BDT")
        check("currency convert no rate -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/currency/convert?amount=100&from=USD&to=EUR&rate=122.5")
        check("currency convert cross pair -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/trips/%d/plan?days=5" % trip_id)
        check("trip plan daily limit", s == 200 and d.get("days") == 5 and d.get("daily_limit") == 2000.0 and d.get("tracking_started") is False, str(d)[:300])
        s, d = u.req("/api/v2/finance/trips", "POST", {"name": "Thailand", "currency": "USD", "rate": 122.5, "budget": 500, "start_date": "2026-12-10", "end_date": "2026-12-14"})
        check("usd trip create", s == 201, str(d)[:200])
        trip2_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/trips/%d/plan" % trip2_id)
        check("trip plan from dates + BDT daily", s == 200 and d.get("days") == 5 and d.get("daily_limit") == 100.0 and d.get("daily_limit_bdt") == 12250.0 and d.get("budget_bdt") == 61250.0, str(d)[:300])
        s, d = u.req("/api/v2/finance/currency/convert?amount=10&from=USD&to=BDT&trip_id=%d" % trip2_id)
        check("currency convert via trip rate", s == 200 and d.get("converted") == 1225.0 and "your saved rate" in d.get("rate_source", ""), str(d)[:300])
        s, d = u.req("/api/v2/finance/trips/%d/start-tracking" % trip2_id, "POST", {})
        check("trip start-tracking creates travel budget", s == 201 and d["budget"]["category"] == "travel" and d["budget"]["month"] == "2026-12" and d["budget"]["limit_amount"] == 61250.0, str(d)[:300])
        first_budget_id = d["budget"]["id"]
        s, d = u.req("/api/v2/finance/trips/%d/start-tracking" % trip2_id, "POST", {})
        check("trip start-tracking idempotent", s == 201 and d["budget"]["id"] == first_budget_id, str(d)[:200])
        s, d = u.req("/api/v2/finance/trips/%d/plan" % trip2_id)
        check("trip plan shows tracking started", s == 200 and d.get("tracking_started") is True, str(d)[:200])

        # 90 market log + weekly comparison
        s, d = u.req("/api/v2/finance/market", "POST", {"item": "Rice 5kg", "price": 350, "log_date": TODAY, "shop": "Local bazar"})
        check("market log create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/market-weekly?week_start=" + TODAY)
        check("market weekly", s == 200 and d.get("total") == 350, str(d)[:300])

        # 91 insurance
        s, d = u.req("/api/v2/finance/insurance", "POST", {"provider": "Pragati", "policy_type": "health", "premium": 12000, "premium_due": "2030-02-01", "coverage": "Hospitalisation up to 5 lakh"})
        check("insurance create", s == 201, str(d)[:200])

        # 92 subscriptions + monthly total (500 + 1200/12 = 600)
        s, d = u.req("/api/v2/finance/subscriptions", "POST", {"name": "Mobile data", "cost": 500, "cycle": "monthly", "renewal_date": "2030-01-05"})
        check("subscription create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/subscriptions", "POST", {"name": "Streaming yearly", "cost": 1200, "cycle": "yearly", "renewal_date": "2030-03-01", "last_used_date": "2026-01-01"})
        check("subscription yearly create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/subscription-total")
        check("subscription monthly total 600", s == 200 and d.get("monthly_total") == 600 and len(d.get("unused", [])) == 1, str(d)[:300])

        # 93 emergency fund plan draft
        s, d = u.req("/api/v2/finance/emergency-plans", "POST", {"title": "Medical emergency", "amount_needed": 60000, "saved_amount": 10000, "deadline": "2030-06-01"})
        check("emergency plan create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/emergency-plan-draft", "POST", {"amount_needed": 60000, "already_saved": 10000, "months": 5})
        check("emergency plan draft 10000/mo", s == 200 and d.get("save_per_month") == 10000, str(d)[:200])

        # 94 offers
        s, d = u.req("/api/v2/finance/offers", "POST", {"store": "Shwapno", "item": "Oil 5L", "old_price": 900, "offer_price": 750, "expiry": "2030-01-31", "coupon": "SAVE10"})
        check("offer create", s == 201 and d["item"]["offer_price"] == 750, str(d)[:200])

        # 95 receipts: JSON + multipart photo upload
        s, d = u.req("/api/v2/finance/receipts", "POST", {"store": "Bazar", "total": 1250, "receipt_date": TODAY, "category": "food"})
        check("receipt create", s == 201, str(d)[:200])
        import urllib.request as _urlreq
        _png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
        _b = "----testboundary"
        _body = (
            ("--" + _b + "\r\nContent-Disposition: form-data; name=\"store\"\r\n\r\nBazar\r\n").encode()
            + ("--" + _b + "\r\nContent-Disposition: form-data; name=\"total\"\r\n\r\n500\r\n").encode()
            + ("--" + _b + "\r\nContent-Disposition: form-data; name=\"receipt_date\"\r\n\r\n" + TODAY + "\r\n").encode()
            + ("--" + _b + "\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"r.png\"\r\nContent-Type: image/png\r\n\r\n").encode()
            + _png + ("\r\n--" + _b + "--\r\n").encode())
        _r = _urlreq.Request(BASE + "/api/v2/finance/receipts-upload", data=_body, method="POST")
        _r.add_header("Content-Type", "multipart/form-data; boundary=" + _b)
        _r.add_header("Cookie", u.cookies)
        _r.add_header("X-CSRF-Token", u.csrf)
        try:
            with _urlreq.urlopen(_r, timeout=10) as _resp:
                _s, _d = _resp.status, json.loads(_resp.read() or b"{}")
        except urllib.error.HTTPError as _e:
            _s, _d = _e.code, json.loads(_e.read() or b"{}")
        check("receipt photo upload", _s == 201 and _d.get("item", {}).get("image_url", "").endswith(".png"), str(_d)[:200])
        s, d = u.req("/api/v2/finance/receipts", "POST", {"store": "x", "total": 1, "receipt_date": TODAY, "category": "nope"})
        check("receipt bad category 400", s == 400, str(s))

        # 96 family budget + members + report
        s, d = u.req("/api/v2/finance/family-budgets", "POST", {"month": MONTH, "category": "food", "limit_amount": 15000})
        check("family budget create", s == 201, str(d)[:200])
        fb_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/family-budgets/%d/family-members" % fb_id, "POST", {"name": "Abba", "share_amount": 8000})
        check("family member create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/family-budget-report?month=" + MONTH)
        check("family budget report", s == 200 and d["budgets"][0].get("spent") == 1200 and d["budgets"][0].get("members"), str(d)[:300])

        # 97 manual alerts
        s, d = u.req("/api/v2/finance/alerts", "POST", {"description": "Unknown bKash transfer", "amount": 9000})
        check("alert create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/alerts-scan")
        check("alerts scan shows manual alert", s == 200 and len(d.get("manual_alerts", [])) == 1, str(d)[:200])

        # 98 event budget + lines + report
        s, d = u.req("/api/v2/finance/events", "POST", {"name": "Birthday", "event_date": "2030-02-10", "guests": 20})
        check("event create", s == 201, str(d)[:200])
        ev_id = d["item"]["id"]
        s, d = u.req("/api/v2/finance/events/%d/event-items" % ev_id, "POST", {"category": "Food", "budgeted": 10000, "spent": 9500})
        check("event item create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/events/%d/report" % ev_id)
        check("event report", s == 200 and d.get("spent_total") == 9500 and d.get("over_budget") is False, str(d)[:300])

        # 99 education expenses
        s, d = u.req("/api/v2/finance/education", "POST", {"student": "Mim", "category": "fee", "amount": 3000, "due_date": "2030-01-10"})
        check("education expense create", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/finance/education", "POST", {"student": "Mim", "category": "nope", "amount": 100})
        check("education bad category 400", s == 400, str(s))

        # generic schedule endpoint
        s, d = u.req("/api/v2/finance/schedule", "POST", {"kind": "nope", "payload": {}, "run_at": "2030-01-01 08:00:00"})
        check("schedule bad kind 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/schedule", "POST", {"kind": "finance_bill_due", "payload": {"bill_id": bill_id}, "run_at": "not-a-date"})
        check("schedule bad run_at 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/bills", "POST", {"title": "Water bill", "amount": 800, "due_date": TODAY})
        check("unpaid bill for scheduler smoke", s == 201, str(d)[:200])
        _smoke_bill = d["item"]["id"]
        s, d = u.req("/api/v2/finance/schedule", "POST", {"kind": "finance_bill_due", "payload": {"bill_id": _smoke_bill}, "run_at": "2020-01-01 08:00:00", "repeat": "once"})
        check("schedule bill due past 201", s == 201 and d.get("job_id"), str(d)[:200])

        # scheduler smoke test: run due jobs in-process against the temp copy
        sys.path.insert(0, DST)
        import scheduler as _sched
        _ran, _failed = _sched.run_due_once()
        check("scheduler ran bill-due job", _ran >= 1 and _failed == 0, "ran=%s failed=%s" % (_ran, _failed))
        s, d = u.req("/api/reminders")
        _rems = d.get("reminders", d if isinstance(d, list) else [])
        check("scheduler created bill reminder", s == 200 and any("Water bill" in (r.get("title") or "") for r in _rems), str(d)[:300])

        # v3 AI intents
        s, d = u.req("/api/v2/finance/loans", "POST", {"title": "Car loan", "total_amount": 50000, "monthly_emi": 5000, "next_due": "2030-06-15"})
        check("second loan for ai check", s == 201, str(d)[:200])
        s, d = u.req("/api/ai/chat", "POST", {"message": "loan status"})
        check("ai loan status", s == 200 and "Car loan" in (d.get("reply") or ""), str(d)[:300])
        s, d = u.req("/api/ai/chat", "POST", {"message": "i lent Sakib 2000"})
        pv = d.get("preview") or {}
        check("ai lend add preview", s == 200 and pv.get("kind") == "finance_lend_add" and pv.get("token"), str(d)[:300])
        if pv.get("token"):
            s, d = u.req("/api/ai/approve", "POST", {"token": pv["token"]})
            check("ai lend approve executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = u.req("/api/v2/finance/lend")
            check("ai lend stored", s == 200 and any(x.get("person") == "Sakib" for x in d.get("items", [])), str(d)[:300])
        s, d = u.req("/api/ai/chat", "POST", {"message": "subscription total"})
        check("ai subscription total", s == 200 and "600" in (d.get("reply") or ""), str(d)[:300])

        # 76 SMS expense tracker: paste SMS -> preview -> approve -> saved
        s, d = u.req("/api/v2/finance/sms/parse", "POST", {"text": "bKash Cash Out Tk 500.00 to 01712345678 successful. TrxID 9AB1234567. Balance Tk 1,250.00"})
        check("sms parse bkash cash-out", s == 200 and d["parsed"]["amount"] == 500 and d["parsed"]["channel"] == "bkash" and d["parsed"]["direction"] == "sent" and d["kind"] == "expense" and d["preview"]["today_spent"] == 1200, str(d)[:400])
        s, d = u.req("/api/v2/finance/sms/parse", "POST", {"text": "Your A/C 1234 credited Tk 50,000.00. Balance Tk 55,000.00."})
        check("sms parse bank credit", s == 200 and d["parsed"]["amount"] == 50000 and d["parsed"]["channel"] == "bank" and d["parsed"]["direction"] == "received" and d["kind"] == "income", str(d)[:300])
        s, d = u.req("/api/v2/finance/sms/parse", "POST", {"text": "Hello, how are you today?"})
        check("sms parse no amount -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/finance/sms/apply", "POST", {"text": "bKash Cash Out Tk 500.00 to 01712345678 successful. TrxID 9AB1234567. Balance Tk 1,250.00"})
        check("sms apply saves expense", s == 201 and d.get("kind") == "expense" and d["item"]["amount"] == 500, str(d)[:300])
        s, d = u.req("/api/v2/finance/summary?month=" + MONTH)
        check("sms expense counted in summary", s == 200 and d.get("expense_total") == 1700, str(d)[:300])
        s, d = u.req("/api/v2/finance/sms/apply", "POST", {"text": "Your A/C 1234 credited Tk 50,000.00. Balance Tk 55,000.00."})
        check("sms apply saves income", s == 201 and d.get("kind") == "income" and d["item"]["amount"] == 50000, str(d)[:300])
        s, d = anon.req("/api/v2/finance/sms/parse", "POST", {"text": "bKash Tk 100"})
        check("sms parse unauth -> 401", s == 401, str(s))


        print("PASS %d/%d" % (passed, passed + failed))
        return 0 if failed == 0 else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
