"""What changed between two versions of a project: by id, and said in one line."""
import copy

import pytest

from copper_and_code_studio.core.changes import compare
from copper_and_code_studio.core.i18n import set_language
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.core.modules import create_module


@pytest.fixture
def project():
    project = Project()
    project.pages[0].name = "main"
    project.add_widget(project.pages[0], "button", {"x": 1}, name="go")
    project.add_widget(project.pages[0], "label", {"text": "a"}, name="title")
    project.pages.append(project.new_page("second"))
    return project


def said(project, change):
    before = copy.deepcopy(project.to_dict())
    change(project)
    after = copy.deepcopy(project.to_dict())
    changes = compare(before, after)
    assert not compare(after, after)
    return changes.text(), changes


def test_nothing_changed(project):
    text, changes = said(project, lambda project: None)
    assert text == "" and not changes and changes.page_to_show is None


def test_widgets_added_changed_and_removed_in_one_line(project):
    def change(project):
        project.remove_widget("go")
        project.find_widget("title").props.update(text="b", x=9)
        project.add_widget(project.pages[0], "slider", name="volume")

    text, changes = said(project, change)
    assert text == "+ volume, title (x, text), − go on main"
    page = changes.pages[0]
    assert [key for key, _name in page.added] == [project.find_widget("volume").id] and page.changed[0][0] == project.find_widget("title").id
    assert changes.page_to_show == project.pages[0].id


def test_a_renamed_widget_is_the_same_one(project):
    assert said(project, lambda project: project.rename_widget("title", "heading"))[0] == "heading (name) on main"


def test_pages(project):
    text, changes = said(project, lambda project: project.pages.append(project.new_page("third")))
    assert text == "+ page third" and changes.page_to_show == project.pages[2].id
    assert said(project, lambda project: project.rename_page(project.pages[1], "other"))[0] == "page other"
    assert said(project, lambda project: project.pages.reverse())[0] == "page third; page main"
    assert said(project, lambda project: project.remove_page(project.pages[0]))[0] == "− page third"


def test_the_order_of_the_widgets_is_a_change_of_the_page(project):
    assert said(project, lambda project: project.pages[0].widgets.reverse())[0] == "page main"


def test_code_modules_and_settings(project):
    def change(project):
        project.code.module = "score = 0"
        project.ensure_handler("go", "CLICKED")
        create_module(project, "tools", "x = 1\n")

    assert said(project, change)[0] == "go (events) on main; code: (General), + go_clicked, + tools.py"
    assert said(project, lambda project: setattr(project.code.handlers["go_clicked"], "body", "pass"))[0] == "code: go_clicked"
    assert said(project, lambda project: project.modules.clear())[0] == "code: − tools.py"
    assert said(project, lambda project: project.set_display_size(320, 240))[0].endswith("project: display")


def test_a_long_list_is_cut(project):
    def change(project):
        for number in range(30):
            project.add_widget(project.pages[1], "label", name=f"n{number}")
        project.find_widget("title").props.update(a=1, b=2, c=3, d=4, e=5)

    text, changes = said(project, change)
    assert "title (a, b, c and 2 more) on main" in text and "+ n0, n1, n2, n3, n4, n5, n6, n7 and 22 more on second" in text
    assert len(changes.pages[1].added) == 30


def test_in_italian(project):
    set_language("it")
    assert said(project, lambda project: project.add_widget(project.pages[0], "label", name="new"))[0] == "+ new in main"
