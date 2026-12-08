import argparse
import datetime

import streamlit as st

import l1

MAX_LENGTH = 100
HANDLERS = {
    "add": l1.add_task, "edit": l1.edit_task, "done": l1.mark_task,
    "undone": l1.mark_task, "delete": l1.delete_task,
}


def label(task):
    return f"{'✔' if task['done'] else '☐'} {task['text']}"


def run_action(command, day, text="", number=None):
    """Виконує операцію функціями з l1 та оновлює сторінку."""
    try:
        if command != "add" and number is None:
            raise ValueError("спочатку виберіть завдання")
        week = l1.load_tasks()
        args = argparse.Namespace(command=command, day=day, text=[text], number=str(number))
        message = HANDLERS[command](week, args)
        l1.save_tasks(week)
    except (ValueError, OSError) as error:
        st.error(f"Помилка: {error}")
    else:
        st.session_state.message = message
        st.rerun()


def week_page():
    st.title("Мій тиждень")
    week = l1.load_tasks()
    all_tasks = [task for tasks in week.values() for task in tasks]
    done, left, percent, _ = l1.count_progress(all_tasks)

    first, second, third = st.columns(3)
    first.metric("Зроблено", done)
    second.metric("Не зроблено", left)
    third.metric("Прогрес", f"{percent}%")
    st.progress(percent)

    for day, name in l1.DAYS.items():
        tasks = week[day]
        info = f"{l1.count_progress(tasks)[2]}%" if tasks else "немає планів"
        with st.expander(f"{name}: {info}", expanded=bool(tasks)):
            for task in tasks:
                st.text(label(task))
            if not tasks:
                st.caption("Додайте завдання на сторінці «Завдання».")


def tasks_page():
    st.title("Завдання")
    if "message" in st.session_state:
        st.success(st.session_state.pop("message"))

    day = st.selectbox("День", list(l1.DAYS), format_func=l1.DAYS.get,
                       index=datetime.date.today().weekday())
    tasks = l1.load_tasks()[day]

    with st.form("add", clear_on_submit=True):
        text = st.text_input("Нове завдання", max_chars=MAX_LENGTH)
        if st.form_submit_button("Додати", type="primary"):
            run_action("add", day, text)

    if not tasks:
        st.info("На цей день ще немає планів. Додайте перше завдання.")
        return

    with st.form("change", clear_on_submit=True):
        number = st.selectbox(
            "Вибране завдання", range(1, len(tasks) + 1), index=None,
            placeholder="Виберіть завдання",
            format_func=lambda n: f"{n}. {label(tasks[n - 1])}",
        )
        new_text = st.text_input("Новий текст (лише для зміни)", max_chars=MAX_LENGTH)
        confirm = st.checkbox("Підтверджую видалення")
        names = ["Змінити", "Виконано", "Зняти позначку", "Видалити"]
        edit, done, undone, delete = [
            column.form_submit_button(name) for column, name in zip(st.columns(4), names)
        ]

    if edit:
        run_action("edit", day, new_text, number)
    elif done:
        run_action("done", day, number=number)
    elif undone:
        run_action("undone", day, number=number)
    elif delete:
        if number is not None and not confirm:
            st.error("Помилка: поставте галочку «Підтверджую видалення»")
        else:
            run_action("delete", day, number=number)


def stats_page():
    st.title("Статистика")
    week = l1.load_tasks()
    if not any(week.values()):
        st.info("Статистика з’явиться після додавання завдань.")
        return

    rows = []
    for position, (day, name) in enumerate(l1.DAYS.items(), 1):
        done, left, percent, _ = l1.count_progress(week[day])
        # номер перед назвою зберігає порядок днів на графіку
        rows.append({"День": f"{position}. {name}", "Зроблено": done,
                     "Не зроблено": left, "Прогрес, %": percent})
    st.dataframe(rows, hide_index=True)
    st.bar_chart(rows, x="День", y=["Зроблено", "Не зроблено"])


st.set_page_config(page_title="TaskHub", page_icon="🗓️")
page = st.navigation([
    st.Page(week_page, title="Мій тиждень", icon="📅", default=True),
    st.Page(tasks_page, title="Завдання", icon="📝"),
    st.Page(stats_page, title="Статистика", icon="📊"),
])
try:
    page.run()
except (ValueError, OSError) as error:
    st.error(f"Помилка: {error}")
