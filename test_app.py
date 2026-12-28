# 나에게 맞는 잠 습관 팁 - 테스트 프로그램 (5주차 통합 테스트)
#
# 실행 방법: 터미널에서  python test_app.py  를 입력한다.
#            app.py 서버는 켜져 있어도, 꺼져 있어도 된다. (시험용 서버를 따로 켠다)
# 하는 일:   답 조합 64가지를 첫 화면부터 버튼을 누르듯 따라가서,
#            결과 화면에 나온 팁이 문서에 정해 둔 팁과 같은지 확인한다.
#            결과는 화면에 요약해 보여 주고, test-result.md 파일에 자세히 적는다.
#
# 기대하는 내용은 "잠 습관 질문·팁 목록" 문서를 보고 아래에 따로 적었다.
# app.py 와 따로 적어 두어야, app.py 가 잘못 바뀌었을 때 찾아낼 수 있다.

import datetime
import itertools
import platform
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from html import unescape
from http.server import HTTPServer
from pathlib import Path

sys.dont_write_bytecode = True  # 테스트 때문에 폴더에 __pycache__ 가 생기지 않게 한다
import app                      # 테스트할 프로그램 (app.py)

FOLDER = Path(__file__).parent
TEST_PORT = 8010                # 시험용 서버가 쓰는 번호. app.py 의 8000과 겹치지 않는다.
BASE = "http://127.0.0.1:" + str(TEST_PORT)
REPEAT = 3                      # 같은 답으로 되풀이해 보는 횟수
TIME_LIMIT = 1.0                # 결과 화면이 나와야 하는 시간(초)


# ---------- 문서에 정해 둔 내용 ----------

QUESTION_COUNT = 6

# 팁 1 ~ 팁 12. 질문 n 에 "예"라고 답하면 팁 2n-1 과 팁 2n 을 보여 줘야 한다.
EXPECTED_TIPS = [
    "잠자기 30분 전에는 휴대폰·TV·컴퓨터를 꺼요.",
    "침대에서는 휴대폰이나 TV를 보지 않아요.",
    "점심을 먹은 뒤에는 카페인 음료를 피해요.",
    "에너지 음료, 커피 우유, 초콜릿, 콜라, 녹차에도 카페인이 있으니 확인해요.",
    "주말에도 평일과 같은 시간에 일어나요.",
    "낮잠은 되도록 피하고, 자더라도 30분을 넘기지 않아요.",
    "잠자기 전에는 술을 마시지 않아요.",
    "잠자기 전에는 많이 먹지 않고, 배가 고프면 가볍게 먹어요.",
    "20분쯤 지나도 잠이 오지 않으면 침대에서 나와 조용한 일을 하다가, 졸릴 때 다시 누워요.",
    "잠자리에서 시계를 자꾸 보지 않아요.",
    "하루에 7시간 이상 잘 수 있게 일찍 잠자리에 들어요.",
    "알람은 침대에서 먼 곳에 두고, 일어나서 꺼요.",
]

PRAISE = "지금 잠 습관이 좋아요"                # 모두 "아니오"일 때만 나오는 문구
NOTICE = "이 팁은 참고용이며 진단이 아니에요."   # 결과 화면에 항상 나오는 문구


# ---------- 화면을 열고 읽는 도구 ----------

class QuietHandler(app.Handler):
    """시험하는 동안에는 주소를 열 때마다 나오는 기록을 화면에 찍지 않는다."""

    def log_message(self, *args):
        pass


# 컴퓨터에 프록시(중간 서버) 설정이 있어도 거치지 않고 바로 연다
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get(path):
    """주소를 열어서 (상태 번호, 화면 글, 걸린 시간)을 돌려준다."""
    start = time.perf_counter()
    try:
        with OPENER.open(BASE + path, timeout=10) as response:
            code = response.status
            text = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:  # 404 같은 "없는 주소"도 화면 글은 읽는다
        code = error.code
        text = error.read().decode("utf-8")
    return code, text, time.perf_counter() - start


def link_of(page, label):
    """화면 글에서 label 이라고 적힌 링크의 주소를 찾는다. 없으면 None 을 돌려준다."""
    found = re.search(r'<a class="[^"]*" href="([^"]*)"[^>]*>' + re.escape(label) + "</a>", page)
    if found:
        return unescape(found.group(1))
    return None


def walk(answers):
    """첫 화면에서 시작해 답을 하나씩 눌러 결과 화면까지 간다.
    (결과 화면 글, 결과 화면이 나오는 데 걸린 시간)을 돌려준다."""
    code, page, seconds = get("/")
    labels = ["시작하기"]
    for answer in answers:
        labels.append("예" if answer == "y" else "아니오")
    for label in labels:
        link = link_of(page, label)
        if link is None:  # 눌러야 할 버튼이 화면에 없으면 더 갈 수 없다
            return "", 0.0
        code, page, seconds = get(link)
    return page, seconds


def tips_on(page):
    """결과 화면 글에서 팁 문장만 뽑는다."""
    found = re.findall(r'<li>(.*?)<span class="source">', page, re.S)
    return [unescape(text).strip() for text in found]


def expected_tips(answers):
    """문서의 규칙대로라면 보여 줘야 하는 팁을 돌려준다."""
    tips = []
    for number, answer in enumerate(answers):
        if answer == "y":
            tips += EXPECTED_TIPS[2 * number: 2 * number + 2]
    return tips


def tip_numbers(tips):
    """팁 문장을 팁 번호로 바꾼다. 문서에 없는 문장은 ? 로 적는다."""
    numbers = []
    for tip in tips:
        if tip in EXPECTED_TIPS:
            numbers.append(str(EXPECTED_TIPS.index(tip) + 1))
        else:
            numbers.append("?")
    return ", ".join(numbers) if numbers else "없음"


# ---------- 확인하는 일 세 가지 ----------

def check_combinations():
    """답 조합 64가지를 REPEAT 번씩 따라가 본다. 조합마다 한 줄씩 기록해 돌려준다."""
    rows = []
    for letters in itertools.product("ny", repeat=QUESTION_COUNT):
        answers = "".join(letters)
        want = expected_tips(answers)
        results = []
        slowest = 0.0
        for _ in range(REPEAT):
            page, seconds = walk(answers)
            results.append(tips_on(page))
            slowest = max(slowest, seconds)
        sources = len(re.findall(r'<span class="source">출처: <a ', page))
        rows.append({
            "answers": answers,
            "want": want,
            "got": results[0],
            "correct": results[0] == want,                        # 문서와 같은 팁이 나왔는가
            "same": all(result == results[0] for result in results),  # 되풀이해도 같은가
            "sources": sources,                                   # 출처 링크가 붙은 팁 개수
            "notice": NOTICE in page,                             # 참고용 안내가 있는가
            "praise": (PRAISE in page) == (want == []),           # 칭찬 문구가 맞게 나왔는가
            "seconds": slowest,
        })
    return rows


def check_back_links():
    """모든 질문 화면과 결과 화면에서, 돌아가는 링크가 한 단계 앞 화면으로 가는지 확인한다."""
    passed = 0
    total = 0
    for count in range(QUESTION_COUNT + 1):  # 지금까지 답한 개수: 0 ~ 6
        for letters in itertools.product("ny", repeat=count):
            answers = "".join(letters)
            if count < QUESTION_COUNT:
                code, page, seconds = get("/question?a=" + answers)
            else:
                code, page, seconds = get("/result?a=" + answers)
            if count == 0:   # 첫 질문에서는 첫 화면으로 돌아간다
                label, want, mark = "첫 화면으로", "/", "시작하기"
            else:            # 그 밖에는 바로 앞 질문으로 돌아간다
                label, want = "이전 질문으로", "/question?a=" + answers[:-1]
                mark = "질문 " + str(count) + " / " + str(QUESTION_COUNT)
            total += 1
            if link_of(page, label) == want:
                code, page, seconds = get(want)
                if code == 200 and mark in page:
                    passed += 1
    return passed, total


def check_wrong_addresses():
    """없는 주소나 잘못된 답을 넣은 주소를 열면 '없는 주소'(404)로 답하는지 확인한다."""
    wrong = ["/nothing", "/result", "/result?a=abc", "/result?a=yy", "/question?a=yyyyyyy", "/app.py"]
    passed = 0
    for path in wrong:
        if get(path)[0] == 404:
            passed += 1
    return passed, len(wrong)


# ---------- 결과 정리 ----------

def verdict(ok):
    return "통과" if ok else "실패"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # 화면에 찍지 못하는 글자가 있어도 멈추지 않게

    try:
        server = HTTPServer(("127.0.0.1", TEST_PORT), QuietHandler)
    except OSError:
        print(str(TEST_PORT) + "번을 이미 다른 프로그램이 쓰고 있어요. 잠시 뒤에 다시 실행하세요.")
        raise SystemExit(1)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    combos = 2 ** QUESTION_COUNT
    print("테스트를 시작해요. 답 조합 " + str(combos) + "가지를 " + str(REPEAT) + "번씩 따라가 봅니다.")

    rows = check_combinations()
    back_passed, back_total = check_back_links()
    wrong_passed, wrong_total = check_wrong_addresses()
    server.shutdown()

    correct = sum(1 for row in rows if row["correct"])
    same = sum(1 for row in rows if row["same"])
    notice = sum(1 for row in rows if row["notice"])
    praise = sum(1 for row in rows if row["praise"])
    tips_shown = sum(len(row["got"]) for row in rows)
    tips_sourced = sum(row["sources"] for row in rows)
    slowest = max(row["seconds"] for row in rows)

    # (항목, 목표, 결과, 통과했는가)
    summary = [
        ("팁 추천 정확도", "100%", f"{correct} / {combos} ({correct * 100 // combos}%)", correct == combos),
        (f"같은 답에 같은 결과 ({REPEAT}회 반복)", "100%", f"{same} / {combos} ({same * 100 // combos}%)", same == combos),
        ("결과 화면이 나오는 시간 (가장 느린 것)", f"{TIME_LIMIT:g}초 이내", f"{slowest:.3f}초", slowest <= TIME_LIMIT),
        ("출처가 붙은 팁", "모든 팁", f"{tips_sourced} / {tips_shown}", tips_sourced == tips_shown),
        ("참고용 안내 문구", "모든 결과 화면", f"{notice} / {combos}", notice == combos),
        ("칭찬 문구 (모두 아니오일 때만)", "모든 조합에서 맞음", f"{praise} / {combos}", praise == combos),
        ("앞 화면으로 돌아가는 링크", "모두 맞음", f"{back_passed} / {back_total}", back_passed == back_total),
        ("없는 주소 처리", "모두 404", f"{wrong_passed} / {wrong_total}", wrong_passed == wrong_total),
    ]
    all_ok = all(ok for name, goal, result, ok in summary)

    # 화면에는 요약만 보여 준다
    for number, (name, goal, result, ok) in enumerate(summary, start=1):
        print(f"{number}. {name}: {result} (목표 {goal}) {verdict(ok)}")
    print("모두 통과했어요." if all_ok else "실패한 항목이 있어요. test-result.md 를 확인하세요.")

    # 파일에는 조합마다 한 줄씩 자세히 적는다
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# 테스트 결과",
        "",
        f"- 실행한 때: {now}",
        f"- 실행한 곳: {platform.system()} {platform.release()}, Python {platform.python_version()}",
        f"- 방법: 시험용 서버를 켜고, 답 조합 {combos}가지를 첫 화면부터 버튼을 누르듯 따라가서 "
        f"결과 화면의 팁을 문서와 비교했다. 조합마다 {REPEAT}번씩 되풀이했다.",
        f"- 종합 판정: {verdict(all_ok)}",
        "",
        "## 요약",
        "",
        "| 항목 | 목표 | 결과 | 판정 |",
        "| --- | --- | --- | --- |",
    ]
    for name, goal, result, ok in summary:
        lines.append(f"| {name} | {goal} | {result} | {verdict(ok)} |")
    lines += [
        "",
        "결과 화면이 나오는 시간은 서버가 화면 글을 보내는 데 걸린 시간이다. 브라우저가 화면을 그리는 시간은 들어 있지 않다.",
        "",
        f"## 답 조합 {combos}가지",
        "",
        "| 조합 | " + " | ".join(f"질문 {n}" for n in range(1, QUESTION_COUNT + 1)) + " | 기대한 팁 | 나온 팁 | 판정 |",
        "| --- | " + " | ".join("---" for n in range(QUESTION_COUNT)) + " | --- | --- | --- |",
    ]
    for number, row in enumerate(rows, start=1):
        answers = " | ".join("예" if answer == "y" else "아니오" for answer in row["answers"])
        ok = row["correct"] and row["same"] and row["notice"] and row["praise"] and row["sources"] == len(row["got"])
        lines.append(f"| {number} | {answers} | {tip_numbers(row['want'])} | {tip_numbers(row['got'])} | {verdict(ok)} |")
    lines += ["", "이 파일은 test_app.py 가 자동으로 만든다. 다시 실행하면 새 결과로 바뀐다.", ""]
    (FOLDER / "test-result.md").write_text("\n".join(lines), encoding="utf-8")
    print("자세한 결과는 test-result.md 파일에 적었어요.")

    raise SystemExit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
