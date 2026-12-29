import json
from unittest import mock

from django.db import connection
from django.http import HttpRequest, QueryDict
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

import pytest

from autocomplete.core import Autocomplete, register
from autocomplete.views import replace_or_toggle, toggle_set

from sample_app.models import Person, PersonFactory, Team, TeamFactory
from tests.conftest import PersonAC

from .utils_for_test import get_soup


def test_items_response_non_multi(client):

    people = PersonFactory.create_batch(5)
    searchable_person = PersonFactory(name="abcdefg")
    searchable_person2 = PersonFactory(name="abcdxyz")

    base_url = reverse("autocomplete:items", kwargs={"ac_name": "PersonAC"})
    qs_dict = QueryDict(mutable=True)
    qs_dict.update(
        {
            "field_name": "myfield_name",
            "component_prefix": "component_name",
            "search": "abcd",
        }
    )
    full_url = f"{base_url}?{qs_dict.urlencode()}"

    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)

    listbox = soup.select_one("div[role='listbox']")
    assert listbox.attrs["id"] == "component_namemyfield_name__items"
    assert "aria-multiselectable" not in listbox.attrs

    # abcd should match two people,
    options = listbox.select("a")
    assert len(options) == 2
    assert "abcdefg" in options[0].get_text()
    assert "abcdxyz" in options[1].get_text()

    assert json.loads(options[0].attrs["hx-vals"]) == {
        "field_name": "myfield_name",
        "component_prefix": "component_name",
        "item": str(searchable_person.id),
    }
    assert json.loads(options[1].attrs["hx-vals"]) == {
        "field_name": "myfield_name",
        "component_prefix": "component_name",
        "item": str(searchable_person2.id),
    }

    highlight_span = listbox.select_one("span.highlight")
    assert highlight_span.get_text() == "abcd"

    assert options[0].attrs["hx-get"] == reverse(
        "autocomplete:toggle", kwargs={"ac_name": "PersonAC"}
    )
    assert (
        options[0].attrs["hx-params"]
        == "myfield_name,field_name,item,component_prefix"
    )
    assert options[0].attrs["hx-include"] == "#component_namemyfield_name"
    assert "component_namemyfield_name__item__" in options[0].attrs["id"]
    assert not options[1].attrs["id"] == options[0].attrs["id"]


def test_items_response_multi(client):

    class PersonAC2(Autocomplete):
        # registry is not cleared between tests, must use unique names

        @classmethod
        def search_items(cls, search, context):
            qs = Person.objects.filter(name__icontains=search)

            return [{"key": person.id, "label": person.name} for person in qs]

        @classmethod
        def get_items_from_keys(cls, keys, context):
            qs = Person.objects.filter(id__in=keys)
            return [{"key": person.id, "label": person.name} for person in qs]

    register(PersonAC2)

    people = PersonFactory.create_batch(5)
    searchable_person = PersonFactory(name="abcdefg")
    searchable_person2 = PersonFactory(name="abcdxyz")

    base_url = reverse("autocomplete:items", kwargs={"ac_name": "PersonAC2"})
    qs_dict = QueryDict(mutable=True)
    qs_dict.update(
        {
            "field_name": "myfield_name",
            "component_prefix": "component_name",
            "search": "abcd",
            "multiselect": True,
        }
    )
    full_url = f"{base_url}?{qs_dict.urlencode()}"

    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)

    listbox = soup.select_one("div[role='listbox']")
    assert listbox.attrs["id"] == "component_namemyfield_name__items"
    assert listbox.attrs["aria-multiselectable"] == "true"
    assert listbox.attrs["aria-description"] == "multiselect"

    # abcd should match two people,
    options = listbox.select("a")
    assert len(options) == 2
    assert "abcdefg" in options[0].get_text()
    assert "abcdxyz" in options[1].get_text()

    assert json.loads(options[0].attrs["hx-vals"]) == {
        "field_name": "myfield_name",
        "component_prefix": "component_name",
        "item": str(searchable_person.id),
        "multiselect": True,
    }
    assert json.loads(options[1].attrs["hx-vals"]) == {
        "field_name": "myfield_name",
        "component_prefix": "component_name",
        "item": str(searchable_person2.id),
        "multiselect": True,
    }

    highlight_span = listbox.select_one("span.highlight")
    assert highlight_span.get_text() == "abcd"

    assert options[0].attrs["hx-get"] == reverse(
        "autocomplete:toggle", kwargs={"ac_name": "PersonAC2"}
    )
    assert (
        options[0].attrs["hx-params"]
        == "myfield_name,field_name,item,component_prefix,multiselect"
    )
    assert options[0].attrs["hx-include"] == "#component_namemyfield_name"
    assert "component_namemyfield_name__item__" in options[0].attrs["id"]
    assert not options[1].attrs["id"] == options[0].attrs["id"]

    # now add abcdefg as member and try again,
    qs_dict.setlist("myfield_name", [searchable_person.id])
    full_url = f"{base_url}?{qs_dict.urlencode()}"

    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)

    options = soup.select("div[role='listbox'] > a")
    assert len(options) == 2
    assert "abcdefg" in options[0].get_text()
    assert "abcdxyz" in options[1].get_text()

    assert options[0].attrs["aria-selected"] == "true"


def test_custom_options(client):

    people = PersonFactory.create_batch(5)
    searchable_person = PersonFactory(name="abcdefg")
    searchable_person2 = PersonFactory(name="abcdxyz")

    base_url = reverse("autocomplete:items", kwargs={"ac_name": "PersonAC"})

    qs_dict = QueryDict(mutable=True)
    qs_dict.update(
        {
            "field_name": "myfield_name",
            "component_prefix": "component_name",
            "search": "abcd",
            "placeholder": "my placeholder",
            "required": True,
            "disabled": True,
        }
    )
    full_url = f"{base_url}?{qs_dict.urlencode()}"

    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)

    result = soup.select_one("div[role='listbox'] a[role='option']")
    hx_params = result.attrs["hx-params"].split(",")
    assert "required" in hx_params
    assert "disabled" in hx_params
    assert "placeholder" in hx_params

    hx_vals = json.loads(result.attrs["hx-vals"])
    assert hx_vals["required"]
    assert hx_vals["disabled"]
    assert hx_vals["placeholder"] == "my placeholder"


def test_limit_results(client):
    people = PersonFactory.create_batch(5)
    searchable_person = PersonFactory(name="abcdefg")
    searchable_person2 = PersonFactory(name="abcdxyz")
    searchable_person3 = PersonFactory(name="abcdxyz2")

    @register
    class LimitedPersonAC(PersonAC):
        max_results = 2
        narrow_search_text = "NARROW IT DOWN"

    base_url = reverse(
        "autocomplete:items", kwargs={"ac_name": "LimitedPersonAC"}
    )
    qs_dict = QueryDict(mutable=True)
    qs_dict.update(
        {
            "field_name": "myfield",
            "search": "abcd",
        }
    )
    full_url = f"{base_url}?{qs_dict.urlencode()}"

    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)
    listbox = soup.select_one("div[role='listbox']")
    results = listbox.select("a")
    assert len(results) == 2

    more_results = listbox.select_one("div.more-results")
    assert "NARROW IT DOWN" in more_results.get_text()


def test_no_results(client):
    @register
    class NoResultsPersonAC(PersonAC):
        max_results = 2
        no_result_text = "NO RESULTS"

    base_url = reverse(
        "autocomplete:items", kwargs={"ac_name": "NoResultsPersonAC"}
    )
    qs_dict = QueryDict(mutable=True)
    qs_dict.update(
        {
            "field_name": "myfield",
            "search": "abcd",
        }
    )
    full_url = f"{base_url}?{qs_dict.urlencode()}"
    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)
    listbox = soup.select_one("div[role='listbox']")
    results = listbox.select("a")
    assert len(results) == 0
    items = listbox.select("span.item")
    assert len(items) == 1
    assert "NO RESULTS" in items[0].get_text()


@pytest.mark.parametrize(
    "search",
    ["", "A", "Al"],
    ids=["empty", "one_character", "two_characters"],
)
def test_query_too_short(client, search):
    base_url = reverse("autocomplete:items", kwargs={"ac_name": "PersonAC"})

    qs_dict = QueryDict(mutable=True)
    qs_dict.update(
        {
            "field_name": "myfield_name",
            "component_prefix": "component_name",
            "search": search,
            "placeholder": "my placeholder",
            "required": True,
            "disabled": True,
        }
    )
    full_url = f"{base_url}?{qs_dict.urlencode()}"

    response = client.get(full_url)
    assert response.status_code == 200

    soup = get_soup(response)

    listbox = soup.select_one("div[role='listbox']")
    results = listbox.select("a")
    assert len(results) == 0

    items = listbox.select("span.item")
    assert len(items) == 1
    assert "Type at least 3 characters" in items[0].get_text()


def test_show_results_on_empty_search(client):
    @register
    class SuggestedPersonAC(PersonAC):
        show_results_on_empty_search = True
        minimum_search_length = 3
        max_results = 2

    for name in ("Alice", "Anna", "Bob"):
        PersonFactory(name=name)

    url = reverse(
        "autocomplete:items", kwargs={"ac_name": "SuggestedPersonAC"}
    )

    def dropdown(search):
        response = client.get(url, {"field_name": "person", "search": search})
        return get_soup(response).select_one("[role='listbox']")

    empty = dropdown("")
    assert len(empty.select("[role='option']")) == 2
    assert "Showing 2 of 3 items" in empty.get_text()
    assert "Type at least" not in empty.get_text()

    for search in ("A", "Al"):
        short = dropdown(search)
        assert not short.select("[role='option']")
        assert "Type at least 3 characters" in short.get_text()

    matches = dropdown("Ali").select("[role='option']")
    assert [item.get_text(strip=True) for item in matches] == ["Alice"]


def test_toggle_set():
    assert toggle_set({1, 2, "3"}, 1) == {2, "3"}

    assert toggle_set({1, 2, "3"}, "1") == {2, "3"}

    assert toggle_set({1, 2, "3"}, 3) == {1, 2}

    assert toggle_set({1, 2, "3"}, "3") == {1, 2}

    assert toggle_set({1, 2, "3"}, 4) == {1, 2, "3", 4}


def test_replace_or_toggle():

    assert replace_or_toggle({1}, 1) == set()
    assert replace_or_toggle({1}, "1") == set()
    assert replace_or_toggle({"1"}, 1) == set()
    assert replace_or_toggle({1}, 2) == {2}


def test_large_querysets(client):
    @register
    class FooPersonAC(PersonAC):
        max_results = 3

    Person.objects.bulk_create([Person(name=f"person{i}") for i in range(10)])
    url = reverse(
        "autocomplete:items", kwargs={"ac_name": FooPersonAC.__name__}
    )

    with (
        CaptureQueriesContext(connection) as queries,
        mock.patch.object(
            FooPersonAC,
            "get_label_for_record",
            wraps=FooPersonAC.get_label_for_record,
        ) as get_label_mock,
    ):
        response = client.get(
            url, {"field_name": "person", "search": "person"}
        )
        assert get_label_mock.call_count == 3

    person_table = connection.ops.quote_name(Person._meta.db_table).upper()
    person_queries = [
        query["sql"].upper()
        for query in queries.captured_queries
        if f"FROM {person_table}" in query["sql"].upper()
    ]
    count_queries = [
        sql for sql in person_queries if sql.startswith("SELECT COUNT(")
    ]
    row_queries = [sql for sql in person_queries if sql not in count_queries]
    assert len(count_queries) == 1
    assert len(row_queries) == 1
    assert row_queries[0].endswith(f"LIMIT {FooPersonAC.max_results}")

    listbox = get_soup(response).select_one("[role='listbox']")
    matches = listbox.select("[role='option']")

    expected_persons = [f"person{i}" for i in range(3)]
    assert [item.get_text(strip=True) for item in matches] == expected_persons
    assert "Showing 3 of 10 items" in listbox.get_text()


def test_selected_items_shown_before_limited_search_results(client):
    @register
    class SelectedPersonAC(PersonAC):
        max_results = 2

        @classmethod
        def get_queryset(cls):
            return super().get_queryset().order_by("id")

    matching = PersonFactory(name="Alice")
    # even though "Bob" does not match, it is selected and is expected in the results
    non_matching = PersonFactory(name="Bob")
    for name in ("Alina", "Alison", "Alicia"):
        PersonFactory(name=name)

    url = reverse("autocomplete:items", kwargs={"ac_name": "SelectedPersonAC"})
    with mock.patch.object(
        SelectedPersonAC,
        "get_label_for_record",
        wraps=SelectedPersonAC.get_label_for_record,
    ) as get_label_mock:
        response = client.get(
            url,
            {
                "field_name": "person",
                "person": [matching.pk, non_matching.pk],
                "multiselect": True,
                "search": "Ali",
            },
        )
        assert get_label_mock.call_count == 4

    listbox = get_soup(response).select_one("[role='listbox']")
    options = listbox.select("[role='option']")
    actual_persons = [
        (item.get_text(strip=True), item["aria-selected"]) for item in options
    ]
    expected_persons = [
        ("Alice", "true"),
        ("Bob", "true"),
        ("Alina", "false"),
        ("Alison", "false"),
    ]
    assert actual_persons == expected_persons
    assert "Showing 4 of 5 items" in listbox.get_text()
