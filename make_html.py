# 파이썬이 없는 컴퓨터에서도 열리는 파일을 만드는 프로그램
#
# 하는 일: app.py 가 만드는 화면을 모두 모아서 "잠 습관 팁.html" 파일 하나에 담는다.
#          그 파일은 브라우저만 있으면 더블클릭해서 바로 쓸 수 있다.
# 실행 방법: 터미널에서  python make_html.py  를 입력한다.
# 언제 실행하나: app.py 의 질문이나 팁, 화면 파일, style.css 를 고친 뒤에 다시 실행한다.

import re

import app

FILE_NAME = "잠 습관 팁.html"

# 화면이 한 번에 하나만 보이게 하는 꾸미기 규칙.
# 주소 끝에 #이름 이 붙으면, 브라우저가 그 이름의 화면을 "고른 화면"(:target)으로 본다.
ONE_SCREEN = """
/* 한 파일에 담은 화면 중에서 고른 화면 하나만 보여 준다 */
.screen { display: none; }
.screen:target { display: block; }

/* 첫 화면은 다른 화면을 고르지 않았을 때만 보인다 */
.screen:target ~ #home { display: none; }
"""


def all_answers(length):
    """답의 모든 조합을 만든다. 길이가 2면 yy, yn, ny, nn 이 된다."""
    combinations = [""]
    for _ in range(length):
        combinations = [answers + letter for answers in combinations for letter in "yn"]
    return combinations


def change_links(text):
    """서버의 주소(/question?a=yn)를 파일 안의 화면 이름(#q-yn)으로 바꾼다."""
    text = re.sub(r'href="/question\?a=([yn]*)"', r'href="#q-\1"', text)   # 질문 화면
    text = re.sub(r'href="/result\?a=([yn]*)"', r'href="#r-\1"', text)     # 결과 화면
    text = re.sub(r'href="/(source-\w+)\.html"', r'href="#\1"', text)      # 출처를 한국어로 옮긴 화면
    text = text.replace('href="/question"', 'href="#q-"')                  # 첫 번째 질문
    text = text.replace('href="/"', 'href="#home"')                        # 첫 화면
    return text


def screen(page, name, kind="card screen"):
    """화면 하나에서 가운데 내용(main)만 꺼내고, 이름(id)을 붙인다."""
    content = re.search(r'<main class="card">(.*)</main>', page, re.DOTALL).group(1)
    content = re.sub(r"\s*<!--.*?-->", "", content, flags=re.DOTALL)       # 설명 글은 뺀다
    return f'<div class="{kind}" id="{name}">{change_links(content)}</div>\n'


def make():
    """모든 화면을 모아 HTML 글 하나로 만든다. (글, 화면 개수)를 돌려준다."""
    total = len(app.QUESTIONS)
    screens = []
    for length in range(total):                      # 질문 화면
        for answers in all_answers(length):
            screens.append(screen(app.question_page(answers), "q-" + answers))
    for answers in all_answers(total):               # 결과 화면
        screens.append(screen(app.result_page(answers), "r-" + answers))
    for file_name in app.KOREAN_PAGES.values():      # 출처를 한국어로 옮긴 화면
        screens.append(screen(app.read_file(file_name), file_name.replace(".html", "")))
    # 첫 화면은 맨 뒤에 둔다. (ONE_SCREEN 의 ~ 는 "뒤에 있는 것"만 고를 수 있다)
    screens.append(screen(app.home_page(), "home", "card"))

    text = f"""<!DOCTYPE html>
<!-- make_html.py 가 만든 파일입니다. 직접 고치지 말고, app.py 등을 고친 뒤 make_html.py 를 다시 실행하세요. -->
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>나에게 맞는 잠 습관 팁</title>
<style>
{app.read_file("style.css")}{ONE_SCREEN}</style>
</head>
<body>
{"".join(screens)}</body>
</html>
"""
    return text, len(screens)


if __name__ == "__main__":
    text, count = make()
    (app.FOLDER / FILE_NAME).write_text(text, encoding="utf-8")
    print(f"화면 {count}개를 담아 {FILE_NAME} 파일을 만들었어요.")
