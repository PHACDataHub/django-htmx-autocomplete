from django.urls import reverse

import pytest

from sample_app.models import Person, PersonFactory, Team, TeamFactory

from .selenium_util import (
    click_button,
    get_element,
    get_elements,
    wait_until_attribute,
    wait_until_selector,
    wait_until_selector_gone,
    wait_until_stale,
)

# tag the whole module
pytestmark = [
    pytest.mark.selenium,
    pytest.mark.django_db(transaction=True),
]


def test_input_attrs_on_dynamically_added_formset_row(live_server, driver):
    TeamFactory()
    driver.get(live_server.url + reverse("dynamic_formset_example"))
    wait_until_attribute(
        driver,
        "#teams-0-team_lead__textinput",
        "aria-label",
        "Team lead autocomplete",
        timeout=2,
    )

    click_button(driver, "#add-another")

    new_input = "#formlist #teams-1-team_lead__textinput"
    wait_until_selector(driver, new_input)
    assert get_element(driver, new_input).get_dom_attribute("aria-label") == (
        "Team lead autocomplete"
    )


def test_input_attrs_survive_form_swap(live_server, driver):
    team = TeamFactory()
    url = reverse("example_w_input_attrs", args=[team.pk])
    driver.get(live_server.url + url)
    wait_until_attribute(
        driver,
        "#team_lead__textinput",
        "data-input-attrs",
        "sample-app",
        timeout=2,
    )
    old_input = get_element(driver, "#team_lead__textinput")

    driver.execute_script(
        """
        const form = arguments[0].closest('form');
        return htmx.ajax('GET', window.location.href, {
            target: form.parentElement,
            select: 'form',
            swap: 'innerHTML',
        });
        """,
        old_input,
    )
    wait_until_stale(driver, old_input)

    wait_until_attribute(
        driver,
        "#team_lead__textinput",
        "data-input-attrs",
        "sample-app",
        timeout=2,
    )
    wait_until_attribute(
        driver,
        "#members__textinput",
        "placeholder",
        "Select CUSTOM team members",
        timeout=2,
    )


def test_single_select_live_widget(live_server, driver):
    p1 = PersonFactory(name="Sample Leader")
    p2 = PersonFactory(name="Sample Member 2")
    p3 = PersonFactory(name="Sample Member 3")
    t1 = TeamFactory(team_lead=p2)
    t1.members.set([p2, p3])

    url = reverse("example_w_input_attrs", args=[t1.pk])

    driver.get(live_server.url + url)

    wait_until_attribute(
        driver,
        "input#team_lead__textinput",
        "aria-label",
        "Team lead autocomplete",
        timeout=2,
    )
    wait_until_attribute(
        driver,
        "input#team_lead__textinput",
        "data-input-attrs",
        "sample-app",
        timeout=2,
    )

    def get_info_txt():
        info = get_element(driver, "#team_lead__info")
        return info.get_attribute("innerHTML").replace("\n", " ")

    listbox = get_element(driver, "div[role='listbox']")
    assert not listbox.get_attribute("innerHTML")

    click_button(driver, "input#team_lead__textinput")

    listbox = get_element(driver, "div[role='listbox']")

    assert "1 result available" in get_info_txt()

    assert listbox.is_displayed()
    html = listbox.get_attribute("outerHTML")

    options = listbox.find_elements("css selector", "a[role='option']")
    assert len(options) == 1

    # click the option to un-select it
    click_button(driver, "a[role='option']")

    assert "Nothing selected" in get_info_txt()

    # activate the list box again by clicking the input
    click_button(driver, "input#team_lead__textinput")

    option = get_element(driver, "div[role='listbox'] span.item")
    assert "Type at least" in option.get_attribute("outerHTML")

    assert "Type at least" in get_info_txt()

    input = get_element(driver, "input#team_lead__textinput")
    input.send_keys("Sample")

    wait_until_selector(driver, "div[role='listbox'] a[role='option']")

    options = get_elements(driver, "div[role='listbox'] a[role='option']")

    assert len(options) == 3

    assert "3 results available" in get_info_txt()

    click_button(driver, "a[role='option']")
    assert "Sample" in get_info_txt()
    assert "selected" in get_info_txt()

    # now check that the selected option is in the input box
    wait_until_attribute(
        driver,
        "input#team_lead__textinput",
        "aria-label",
        "Team lead autocomplete",
        timeout=2,
    )
    input = get_element(driver, "input#team_lead__textinput")
    assert input.get_attribute("data-input-attrs") == "sample-app"
    assert input.get_attribute("value") == "Sample Leader"

    # and that the invisible input has the correct value
    hidden_input = get_element(driver, "input[name='team_lead']")
    assert hidden_input.get_attribute("value") == str(p1.pk)

    # finally, submit the form and check the value is saved
    click_button(driver, "input[type='submit']")

    team = Team.objects.get(pk=t1.pk)
    assert team.team_lead == p1


def test_multi_select_live_widget(live_server, driver):
    p1 = PersonFactory(name="Sample Member 1")
    p2 = PersonFactory(name="Sample Member 2")
    p3 = PersonFactory(name="Sample Member 3")
    p4 = PersonFactory(name="Sample Member 4")
    p4 = PersonFactory(name="Sample Member 5")
    t1 = TeamFactory(team_lead=p1)
    t1.members.set([p1, p2])

    url = reverse("edit_team", args=[t1.pk])

    driver.get(live_server.url + url)

    def get_sr_text():
        info = get_element(driver, "#members__sr_description")
        return info.get_attribute("innerHTML").replace("\n", " ")

    sr_text = get_sr_text()
    assert "2  selected." in sr_text
    assert "Sample Member 1 selected," in sr_text
    assert "Sample Member 2 selected," in sr_text
    assert "Press backspace to delete the last selected item." in sr_text

    # add a member - click the input box
    click_button(driver, "input#members__textinput")

    wait_until_selector(driver, "div[role='listbox'].show")

    sr_text = get_sr_text()
    assert "Sample member 1 selected,"
    assert "Sample Member 2 selected," in sr_text
    assert "Press backspace to delete the last selected item." in sr_text

    listbox = get_element(driver, "#members__container div[role='listbox']")
    assert listbox.is_displayed()
    options = listbox.find_elements(
        "css selector",
        "#members__container a[role='option'][aria-selected='true']",
    )
    # although options require ≥ 3 characters to search, selected options are already shown
    assert len(options) == 2

    # unselect the first option
    click_button(driver, "#members__container a[role='option']")

    wait_until_selector_gone(
        driver, "div#members__container li.chip:nth-child(2)"
    )

    sr_text = get_sr_text()
    assert "1  selected." in sr_text

    # check the chips and hidden inputs are both updated
    chips = get_elements(driver, "div#members__container li.chip")
    assert len(chips) == 1
    hidden_inputs = get_elements(driver, "input[name='members']")
    assert len(hidden_inputs) == 1

    # unselect the other option, this time with the chip button
    # click the 'x' button on the chip
    click_button(driver, "div#members__container li.chip a")

    wait_until_selector_gone(driver, "div#members__container li.chip")

    # now nothing should be selected
    chips = get_elements(driver, "div#members__container li.chip")
    assert len(chips) == 0

    hidden_inputs = get_elements(
        driver, "#members__container input[name='members']"
    )
    assert len(hidden_inputs) == 1
    assert not hidden_inputs[0].get_attribute("value")

    assert "" == get_sr_text().strip()

    # finally, select a member and save

    click_button(driver, "input#members__textinput")

    input = get_element(driver, "input#members__textinput")
    input.send_keys("Sample")
    wait_until_selector(
        driver, "div[role='listbox'] a[role='option']:nth-child(1)"
    )
    click_button(
        driver, "div[role='listbox'] a[role='option']:nth-child(1)"
    )  # p1

    wait_until_selector_gone(driver, "#members__items.show")
    wait_until_attribute(
        driver,
        "input#members__textinput",
        "value",
        "",
        timeout=2,
    )

    # now check the input is cleared
    input = get_element(driver, "input#members__textinput")
    assert input.get_attribute("value") == ""

    click_button(driver, "input[type='submit']")

    team = Team.objects.get(pk=t1.pk)
    assert list(team.members.all()) == [p1]
