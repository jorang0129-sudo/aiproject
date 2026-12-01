
import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI
import json

# ==================================================
# 1. 페이지 기본 설정
# ==================================================

st.set_page_config(
    page_title="AI 소감문 작성 도우미",
    page_icon="✍️",
    layout="wide"
)

# ==================================================
# 2. 디자인 CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background: #ffffff;
}

.block-container {
    max-width: 1050px;
    padding-top: 2.5rem;
    padding-bottom: 4rem;
}

h1 {
    color: #26364a;
    font-weight: 800;
}

h2, h3 {
    color: #334155;
}

p, label {
    color: #475569;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    border-radius: 10px;
    border: 1px solid #dbe3ec;
}

.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 45px;
    border: 1px solid #dbe3ec;
}

.stButton > button[kind="primary"] {
    background-color: #334e68;
    color: white;
    border: none;
}

.stButton > button[kind="primary"]:hover {
    background-color: #486581;
}

[data-testid="stCheckbox"] {
    padding: 3px 0;
}

.info-box {
    background: #f5f8fc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 18px;
    margin: 12px 0;
    color: #334155;
}

.header-box {
    background: #f7f9fc;
    border: 1px solid #e8edf3;
    border-radius: 16px;
    padding: 25px;
    margin-bottom: 25px;
}

.word-count {
    color: #334e68;
    font-size: 16px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. 핵심 단어 20개 및 뜻
# ==================================================

WORD_GROUPS = {
    "배움과 깨달음": {
        "성찰": "자신의 행동이나 마음을 깊이 돌이켜 살핌",
        "깨달음": "생각이나 경험을 통해 새로운 이치를 알게 됨",
        "통찰": "사물이나 현상의 본질을 꿰뚫어 봄",
        "터득": "깊이 생각하여 이치를 깨달아 앎",
        "영감": "창조적이고 새로운 생각이나 자극"
    },

    "성장과 변화": {
        "도약": "한 단계 더 높이 발전함",
        "원동력": "어떤 일을 해나가는 데 근본이 되는 힘",
        "전환점": "생각이나 방향이 크게 바뀌는 계기",
        "내실": "겉으로 드러나지 않는 속의 실속이나 알맹이",
        "함양": "능력이나 품성 등을 기르고 닦음"
    },

    "감동과 마음가짐": {
        "울림": "마음속 깊이 퍼지는 감동이나 여운",
        "여운": "일이 끝난 뒤에도 마음속에 남아 있는 느낌",
        "경외감": "공경하면서도 두려워하는 마음",
        "초심": "처음에 품었던 순수하고 열정적인 마음",
        "소명": "맡겨진 중대한 임무나 사명감"
    },

    "태도와 다짐": {
        "정진": "마음을 다잡아 힘써 나아감",
        "실천": "생각한 바를 실제로 행함",
        "기여": "어떤 일이나 발전에 도움이 되도록 이바지함",
        "연대": "여럿이 함께 뜻을 모아 서로 연결됨",
        "지평": "활동이나 인식의 범위"
    }
}

ALL_WORDS = [
    word
    for group in WORD_GROUPS.values()
    for word in group
]


# ==================================================
# 4. GPT 소감문 생성 함수
# ==================================================

def generate_reflection(
    education,
    target_length,
    selected_words,
    simple_thought,
    regenerate=False
):

    api_key = st.secrets.get("gpt_api", "")

    if not api_key:
        raise ValueError(
            "Streamlit Secrets에 gpt_api API 키가 등록되어 있는지 확인해주세요."
        )

    client = OpenAI(api_key=api_key)

    # 선택 단어와 뜻 전달
    word_info = []

    for word in selected_words:
        for group in WORD_GROUPS.values():
            if word in group:
                word_info.append(
                    f"- {word}: {group[word]}"
                )

    word_text = "\n".join(word_info)

    # 사용자 소감
    thought_text = simple_thought.strip()

    if not thought_text:
        thought_text = "사용자가 별도의 소감을 입력하지 않았습니다."

    # GPT 작성 지침
    instructions = """
너는 학생들의 교육 소감문 작성을 도와주는 글쓰기 전문가야.

다음 규칙을 반드시 지켜서 소감문을 작성해.

1. 자연스럽고 학생다운 문체를 사용해.
2. 지나치게 어려운 표현이나 인위적인 문장은 피해야 해.
3. 학생이 직접 교육에 참여하고 느낀 것처럼 자연스럽게 작성해.
4. 교육의 내용과 목적에 맞는 소감문을 작성해.
5. 사용자가 입력한 간단한 소감이 있다면 적극적으로 반영해.
6. 선택된 핵심 단어를 하나도 빠뜨리지 말고 모두 포함해.
7. 핵심 단어를 단순히 나열하지 말고 문장 속에 자연스럽게 활용해.
8. 단어의 뜻과 문맥이 서로 어울리도록 작성해.
9. 교육과 관련 없는 내용을 임의로 만들어내지 마.
10. 서론, 본론, 마무리가 자연스럽게 이어지도록 작성해.
11. 소감문 본문만 출력해. 제목, 설명, 인사말, 따옴표는 작성하지 마.
12. 띄어쓰기와 맞춤법을 정확하게 지켜.
13. 반드시 요청된 글자 수에 최대한 정확하게 맞춰 작성해.

글자 수는 공백과 문장부호를 포함한 파이썬 len() 기준이야.
"""

    user_input = f"""
[교육 종류]
{education}

[목표 글자 수]
정확히 {target_length}자

[글자 수 계산 기준]
공백, 띄어쓰기, 문장부호 포함

[반드시 포함할 핵심 단어]
{word_text}

[학생이 입력한 간단한 소감]
{thought_text}

[추가 요청]
선택된 핵심 단어를 모두 자연스럽게 포함해서
학생다운 소감문을 작성해줘.

목표 글자 수는 {target_length}자야.
"""

    if regenerate:
        user_input += """
이번에는 이전과는 다른 문장 구성과 표현을 사용해
새로운 소감문을 작성해줘.
"""

    max_tokens = min(
        8000,
        max(800, target_length * 2)
    )

    # 첫 번째 생성
    response = client.responses.create(
        model="gpt-5.5",
        instructions=instructions,
        input=user_input,
        max_output_tokens=max_tokens
    )

    result = response.output_text.strip()

    # 줄바꿈 형식 정리
    result = result.replace("\r\n", "\n")

    # 글자 수 확인 후 한 번 더 조정
    if len(result) != target_length:

        correction_input = f"""
다음 소감문을 수정해줘.

[현재 소감문]
{result}

[목표 글자 수]
정확히 {target_length}자

[현재 글자 수]
{len(result)}자

공백과 문장부호도 모두 글자 수에 포함해.

기존 소감문의 자연스러운 문체와 의미를 유지하고,
선택된 핵심 단어도 모두 유지하면서
목표 글자 수인 {target_length}자에 맞춰 수정해줘.

소감문 본문만 출력해.
"""

        correction = client.responses.create(
            model="gpt-5.5",
            instructions=instructions,
            input=correction_input,
            max_output_tokens=max_tokens
        )

        result = correction.output_text.strip()
        result = result.replace("\r\n", "\n")

    return result


# ==================================================
# 5. 제목
# ==================================================

st.markdown("""
<div class="header-box">
    <h1>✍️ AI 소감문 작성 도우미</h1>
    <p>
        교육에서 배운 점과 느낀 점을 바탕으로
        나만의 소감문을 만들어보세요!
    </p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# 6. 교육 종류 입력
# ==================================================

st.subheader("📚 1. 어떤 교육을 받았나요?")

education = st.text_input(
    "교육 종류를 입력해주세요.",
    placeholder="예: 인공지능 윤리 교육, 정보보안 교육, 진로 교육 등"
)


# ==================================================
# 7. 글자 수 입력
# ==================================================

st.subheader("📝 2. 원하는 글자 수")

target_length = st.number_input(
    "소감문의 글자 수를 입력해주세요. (공백 포함)",
    min_value=100,
    max_value=3000,
    value=500,
    step=50
)

st.caption(
    "※ 글자 수는 띄어쓰기와 문장부호를 포함해서 계산합니다."
)


# ==================================================
# 8. 핵심 단어 선택
# ==================================================

st.divider()

st.subheader("🔑 3. 소감문에 포함할 핵심 단어")

st.write(
    "아래 20개 단어 중 최소 5개, 최대 15개를 선택해주세요."
)

# 4개 영역으로 나누어 한 화면에 표시
columns = st.columns(4)

for column, (group_name, words) in zip(
    columns,
    WORD_GROUPS.items()
):

    with column:

        st.markdown(f"**{group_name}**")

        for word, meaning in words.items():

            st.checkbox(
                word,
                key=f"word_{word}",
                help=meaning
            )

# 선택된 단어 확인
selected_words = [
    word
    for word in ALL_WORDS
    if st.session_state.get(f"word_{word}", False)
]

word_count = len(selected_words)

st.markdown(
    f"""
    <div class="info-box">
        <span class="word-count">
            선택한 단어: {word_count} / 15개
        </span>
    </div>
    """,
    unsafe_allow_html=True
)

if word_count < 5:
    st.warning("핵심 단어를 최소 5개 선택해주세요.")

elif word_count > 15:
    st.error("핵심 단어는 최대 15개까지 선택할 수 있습니다.")

else:
    st.success("핵심 단어 선택이 완료되었습니다!")


# ==================================================
# 9. 간단한 소감 입력 (선택 사항)
# ==================================================

st.divider()

st.subheader("💭 4. 간단한 소감 입력 (선택 사항)")

simple_thought = st.text_area(
    "교육을 받고 느낀 점이나 기억에 남는 내용을 자유롭게 적어주세요.",
    placeholder=(
        "예: 평소에 잘 몰랐던 내용을 새롭게 알게 되었고, "
        "앞으로 배운 내용을 생활 속에서 실천하고 싶다."
    ),
    height=120
)

st.caption(
    "※ 입력하지 않아도 AI가 교육 종류와 선택 단어를 활용해 작성합니다."
)


# ==================================================
# 10. 소감문 생성 버튼
# ==================================================

st.divider()

can_generate = (
    education.strip() != ""
    and 5 <= word_count <= 15
)

col1, col2 = st.columns(2)

with col1:

    generate_clicked = st.button(
        "✨ 소감문 생성하기",
        type="primary",
        use_container_width=True,
        disabled=not can_generate
    )

with col2:

    regenerate_clicked = False

    if st.session_state.get("generated_reflection"):

        regenerate_clicked = st.button(
            "🔄 다시 작성하기",
            use_container_width=True,
            disabled=not can_generate
        )


# ==================================================
# 11. GPT API 실행
# ==================================================

if generate_clicked or regenerate_clicked:

    try:

        with st.spinner(
            "AI가 선택한 단어를 활용해 소감문을 작성하고 있어요... ✍️"
        ):

            result = generate_reflection(
                education=education,
                target_length=int(target_length),
                selected_words=selected_words,
                simple_thought=simple_thought,
                regenerate=regenerate_clicked
            )

            st.session_state.generated_reflection = result

            # 수정용 입력창에 새 결과 반영
            st.session_state.edited_reflection = result

    except Exception as e:

        st.error(
            f"소감문 생성 중 오류가 발생했습니다: {e}"
        )


# ==================================================
# 12. 결과 출력 및 직접 수정
# ==================================================

if st.session_state.get("generated_reflection"):

    st.divider()

    st.subheader("🎉 5. 완성된 소감문")

    st.info(
        "완성된 소감문을 직접 수정할 수 있습니다. "
        "수정한 내용은 아래 글자 수에 바로 반영됩니다."
    )

    edited_text = st.text_area(
        "소감문 (자유롭게 수정 가능)",
        key="edited_reflection",
        height=350
    )

    # 실시간 글자 수 계산
    actual_length = len(edited_text)

    st.markdown(
        f"""
        <div class="info-box">
            <span class="word-count">
                📏 현재 글자 수: {actual_length}자
            </span>
            <br>
            목표 글자 수: {int(target_length)}자
        </div>
        """,
        unsafe_allow_html=True
    )

    if actual_length == int(target_length):
        st.success("목표 글자 수와 정확히 일치합니다! 🎉")

    elif actual_length < int(target_length):
        st.caption(
            f"목표보다 {int(target_length) - actual_length}자 적습니다."
        )

    else:
        st.caption(
            f"목표보다 {actual_length - int(target_length)}자 많습니다."
        )

    # ==================================================
    # 13. 복사 버튼
    # ==================================================

    st.markdown("### 📋 소감문 복사하기")

    # 수정된 소감문을 안전하게 JavaScript 문자열로 전달
    safe_text = json.dumps(
        edited_text,
        ensure_ascii=False
    )

    copy_html = f"""
    <div style="
        font-family: Arial, sans-serif;
        display: flex;
        align-items: center;
        gap: 12px;
    ">

        <button onclick="copyText()" style="
            background-color: #334e68;
            color: white;
            border: none;
            border-radius: 9px;
            padding: 12px 22px;
            font-size: 15px;
            font-weight: bold;
            cursor: pointer;
        ">
            📋 소감문 복사하기
        </button>

        <span id="copy-status"
        style="color: #334e68; font-size: 13px;">
        </span>

    </div>

    <script>

    const reflectionText = {safe_text};

    async function copyText() {{

        const status = document.getElementById("copy-status");

        try {{

            if (navigator.clipboard && window.isSecureContext) {{

                await navigator.clipboard.writeText(reflectionText);

            }} else {{

                const textarea = document.createElement("textarea");

                textarea.value = reflectionText;

                document.body.appendChild(textarea);

                textarea.select();

                const success = document.execCommand("copy");

                textarea.remove();

                if (!success) {{
                    throw new Error("복사 실패");
                }}
            }}

            status.innerText = "복사 완료! 😊";

        }} catch (error) {{

            status.innerText = "복사에 실패했습니다. 다시 시도해주세요.";

        }}
    }}

    </script>
    """

    components.html(
        copy_html,
        height=65
    )

    st.caption(
        "※ 복사 버튼은 현재 수정된 소감문을 복사합니다."
    )

    st.divider()

    st.markdown(
        """
        <div style="
            text-align:center;
            color:#94a3b8;
            padding:20px;
        ">
            AI와 함께 만드는 나만의 소감문 ✨
        </div>
        """,
        unsafe_allow_html=True
    )

</>
