# 나에게 맞는 잠 습관 팁 - 웹 서버 프로그램
#
# 실행 방법: "잠 습관 팁 실행.bat" 파일을 더블클릭하거나, 터미널에서  python app.py  를 입력한다.
#            브라우저가 열리지 않으면 http://localhost:8000 을 직접 연다.
# 끄는 방법: 열린 창을 닫거나, 터미널에서 Ctrl + C 를 누른다.
# 이 파일을 고친 뒤에는 서버를 껐다가 다시 켜야 바뀐 내용이 적용된다.
#
# Python에 들어 있는 기본 기능만 쓰므로 따로 설치할 것이 없다.

from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import os
import webbrowser

FOLDER = Path(__file__).parent  # 이 파일(app.py)이 들어 있는 폴더
PORT = 8000                     # 서버가 쓰는 번호(포트)


# ---------- 내용: 질문, 팁, 출처 ("잠 습관 질문·팁 목록" 문서와 같다) ----------

# 질문 목록. 모두 "예" 또는 "아니오"로 답한다.
# 질문을 더하려면 QUESTIONS, TOPICS, TIPS 세 곳에 같은 순서로 한 묶음씩 더한다.
QUESTIONS = [
    "잠들기 직전까지 휴대폰이나 TV를 보나요?",
    "점심을 먹은 뒤에도 커피 같은 카페인 음료를 마시나요?",
    "자고 일어나는 시간이 날마다 다른가요?",
    "잠자기 전에 술을 마시거나 야식을 많이 먹나요?",
    "잠이 오지 않아도 침대에 계속 누워 있나요?",
    "알람이 울려도 못 듣거나 다시 잠들 때가 많나요?",
]

# 결과 화면에서 팁 묶음 위에 붙이는 짧은 이름 (질문 순서와 같다)
TOPICS = [
    "잠들기 전 휴대폰·TV",
    "오후의 카페인",
    "자고 일어나는 시간",
    "잠자기 전 술과 야식",
    "잠이 오지 않을 때",
    "알람에 못 일어날 때",
]

# 질문마다 팁 2개. "예"라고 답한 질문의 팁만 보여 준다.
# 한 줄은 (팁 문장, 출처 이름들) 이다.
TIPS = [
    [   # 질문 1의 팁
        ("잠자기 30분 전에는 휴대폰·TV·컴퓨터를 꺼요.", ["미국 질병통제예방센터", "미국수면의학회"]),
        ("침대에서는 휴대폰이나 TV를 보지 않아요.", ["국가트라우마센터"]),
    ],
    [   # 질문 2의 팁
        ("점심을 먹은 뒤에는 카페인 음료를 피해요.", ["미국 질병통제예방센터", "미국수면의학회"]),
        ("에너지 음료, 커피 우유, 초콜릿, 콜라, 녹차에도 카페인이 있으니 확인해요.",
         ["식품의약품안전처", "대한수면학회"]),
    ],
    [   # 질문 3의 팁
        ("주말에도 평일과 같은 시간에 일어나요.", ["미국수면의학회"]),
        ("낮잠은 되도록 피하고, 자더라도 30분을 넘기지 않아요.", ["국가트라우마센터"]),
    ],
    [   # 질문 4의 팁
        ("잠자기 전에는 술을 마시지 않아요.", ["미국 질병통제예방센터", "대한수면학회"]),
        ("잠자기 전에는 많이 먹지 않고, 배가 고프면 가볍게 먹어요.", ["미국수면의학회", "대한수면학회"]),
    ],
    [   # 질문 5의 팁
        ("20분쯤 지나도 잠이 오지 않으면 침대에서 나와 조용한 일을 하다가, 졸릴 때 다시 누워요.",
         ["미국수면의학회", "대한수면학회"]),
        ("잠자리에서 시계를 자꾸 보지 않아요.", ["국가트라우마센터"]),
    ],
    [   # 질문 6의 팁
        ("하루에 7시간 이상 잘 수 있게 일찍 잠자리에 들어요.", ["미국 질병통제예방센터", "미국수면의학회"]),
        ("알람은 침대에서 먼 곳에 두고, 일어나서 꺼요.", ["미국 클리블랜드 클리닉"]),
    ],
]

# 출처 이름과 자료 주소
SOURCES = {
    "미국 질병통제예방센터": "https://www.cdc.gov/sleep/about/index.html",
    "미국수면의학회": "https://sleepeducation.org/healthy-sleep/healthy-sleep-habits/",
    "국가트라우마센터": "https://www.korea.kr/news/policyNewsView.do?newsId=148932604",
    "식품의약품안전처": "https://eiec.kdi.re.kr/policy/materialView.do?num=288301&topic=L",
    "대한수면학회": "https://www.sleepmed.or.kr/content/info/hygiene.html",
    "미국 클리블랜드 클리닉": "https://health.clevelandclinic.org/how-to-become-a-morning-person",
}

# 영어로 된 자료는, 참고한 부분을 한국어로 옮긴 화면을 따로 만들어 두었다.
# 한 줄은 (출처 이름: 그 화면의 파일 이름) 이다.
KOREAN_PAGES = {
    "미국 질병통제예방센터": "source-cdc.html",
    "미국수면의학회": "source-aasm.html",
    "미국 클리블랜드 클리닉": "source-cleveland.html",
}


# ---------- 화면 만들기 ----------

def read_file(name):
    """폴더 안의 파일을 읽어서 글자로 돌려준다."""
    return (FOLDER / name).read_text(encoding="utf-8")


# 답은 글자로 기억한다. "예"는 y, "아니오"는 n 이다.
# 예를 들어 "yn" 은 질문 1에 예, 질문 2에 아니오라고 답했다는 뜻이다.
# 답은 저장하지 않고, 다음 화면의 주소 뒤에 붙여서 넘긴다. (예: /question?a=yn)

def is_valid(answers):
    """답이 y 와 n 으로만 되어 있는지 확인한다."""
    return all(letter in "yn" for letter in answers)


def next_link(answers):
    """지금까지의 답을 붙여서 다음 화면의 주소를 만든다."""
    if len(answers) < len(QUESTIONS):
        return "/question?a=" + answers  # 질문이 남았으면 다음 질문으로
    return "/result?a=" + answers        # 질문이 끝났으면 결과 화면으로


def back_link(answers):
    """한 단계 앞 화면의 주소를 만든다. 마지막 답 하나를 지우면 앞 질문이 된다."""
    if answers == "":
        return "/"                       # 첫 질문에서는 첫 화면으로
    return "/question?a=" + answers[:-1]


def home_page():
    """첫 화면을 만든다. 질문 개수는 QUESTIONS 에서 세어 넣는다."""
    page = read_file("home.html")
    return page.replace("{{total}}", str(len(QUESTIONS)))


def moon_width(number):
    """질문이 넘어갈수록 달이 차오르도록, 달의 밝은 부분 너비를 계산한다."""
    first, last = 22, 70                 # 첫 질문은 초승달(22), 마지막 질문은 거의 보름달(70)
    steps = len(QUESTIONS) - 1           # 첫 질문에서 마지막 질문까지 넘어가는 횟수
    if steps == 0:
        return first
    return first + (last - first) * (number - 1) // steps


def question_page(answers):
    """지금까지의 답을 보고 다음 질문 화면을 만든다."""
    number = len(answers) + 1            # 몇 번째 질문인지
    page = read_file("question.html")
    page = page.replace("{{moon}}", str(moon_width(number)))
    page = page.replace("{{number}}", str(number))
    page = page.replace("{{total}}", str(len(QUESTIONS)))
    page = page.replace("{{question}}", QUESTIONS[number - 1])
    page = page.replace("{{yes_link}}", next_link(answers + "y"))
    page = page.replace("{{no_link}}", next_link(answers + "n"))
    page = page.replace("{{back_link}}", back_link(answers))
    if number == 1:                      # 첫 질문에는 앞 질문이 없다
        page = page.replace("{{back_text}}", "첫 화면으로")
    else:
        page = page.replace("{{back_text}}", "이전 질문으로")
    return page


def source_links(names):
    """출처 이름들을 누를 수 있는 링크로 바꾼다. 영어 자료에는 "한국어로 보기"를 덧붙인다."""
    links = []
    for name in names:
        address = escape(SOURCES[name])
        link = f'<a href="{address}" target="_blank" rel="noopener">{escape(name)}</a>'
        if name in KOREAN_PAGES:  # 영어 자료라면 한국어 화면으로 가는 링크를 덧붙인다
            link += f' (<a href="/{KOREAN_PAGES[name]}" target="_blank">한국어로 보기</a>)'
        links.append(link)
    return ", ".join(links)


def tips_for(answers):
    """ "예"라고 답한 질문의 팁을 모아 화면에 넣을 글로 만든다. (글, 팁 개수)를 돌려준다."""
    blocks = ""
    count = 0
    for number, answer in enumerate(answers):  # 질문 순서대로 답을 하나씩 본다
        if answer == "y":                       # "예"라고 답한 질문만
            items = ""
            for text, names in TIPS[number]:
                items += f'<li>{escape(text)}<span class="source">출처: {source_links(names)}</span></li>'
                count += 1
            blocks += f'<section class="tips"><h2>{escape(TOPICS[number])}</h2><ul>{items}</ul></section>'
    return blocks, count


def result_page(answers):
    """답에 맞는 팁을 골라 결과 화면을 만든다."""
    tips, count = tips_for(answers)
    if count == 0:  # 모두 "아니오"라고 답했으면 팁 대신 칭찬 문구
        title = "지금 잠 습관이 좋아요"
        summary = "계속 지켜 주세요."
    else:
        title = "나에게 맞는 잠 습관 팁"
        summary = f'"예"라고 답한 습관에 맞춰 팁 {count}개를 골랐어요.'
    page = read_file("result.html")
    page = page.replace("{{title}}", escape(title))
    page = page.replace("{{summary}}", escape(summary))
    page = page.replace("{{tips}}", tips)
    page = page.replace("{{back_link}}", back_link(answers))  # 마지막 질문으로 돌아가는 주소
    return page


# ---------- 서버 ----------

class Handler(BaseHTTPRequestHandler):
    """브라우저가 주소를 열 때마다 do_GET 이 한 번 실행된다."""

    def do_GET(self):
        url = urlparse(self.path)                        # 주소를 나눈다
        answers = parse_qs(url.query).get("a", [""])[0]  # 주소 뒤에 붙은 답
        count = len(answers)                             # 지금까지 답한 개수
        total = len(QUESTIONS)                           # 질문 개수

        if url.path == "/":                # 첫 화면
            self.send_page(200, home_page(), "text/html")
        elif url.path == "/style.css":     # 화면을 꾸미는 파일
            self.send_page(200, read_file("style.css"), "text/css")
        elif url.path == "/question" and is_valid(answers) and count < total:
            self.send_page(200, question_page(answers), "text/html")  # 질문 화면
        elif url.path == "/result" and is_valid(answers) and count == total:
            self.send_page(200, result_page(answers), "text/html")    # 결과 화면
        elif url.path[1:] in KOREAN_PAGES.values():   # 영어 자료를 한국어로 옮긴 화면
            self.send_page(200, read_file(url.path[1:]), "text/html")
        else:                              # 없는 주소
            self.send_page(404, read_file("notfound.html"), "text/html")

    def send_page(self, code, text, kind):
        """글자를 브라우저로 보낸다. code 200 = 정상, 404 = 없는 주소."""
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Server(HTTPServer):
    """웹 서버. 같은 번호(포트)로 두 번 켜지지 않게 한다."""

    # 윈도우에서는 이 설정을 꺼야, 이미 켜져 있을 때 두 번째가 켜지지 않는다
    allow_reuse_address = os.name != "nt"


if __name__ == "__main__":
    address = "http://localhost:" + str(PORT)
    try:
        server = Server(("localhost", PORT), Handler)
    except OSError:
        # 이미 켜져 있으면 새로 켜지 않고, 켜져 있는 것을 브라우저에서 열기만 한다
        print("웹페이지가 이미 켜져 있어서, 켜져 있는 것을 브라우저에서 엽니다.")
        print()
        print("파일을 고친 뒤라면 고치기 전 내용이 보일 수 있어요.")
        print("그때는 전에 켜 둔 검은 창을 모두 닫고, 다시 실행하세요.")
        webbrowser.open(address)
        raise SystemExit(1)  # 1로 끝내면 실행 파일(.bat)의 창이 닫히지 않아 안내를 읽을 수 있다

    print("웹페이지를 켰어요. 브라우저에서 " + address + " 이 열립니다.")
    print("끄려면 이 창을 닫거나 Ctrl + C 를 누르세요.")
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("서버를 껐어요.")
