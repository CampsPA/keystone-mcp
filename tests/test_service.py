# Used to check the business rules automatically
# tests 1-4 are all related to the 4 possible material status

from datetime import date
import pytest
from app.core import quickbooks_client
from app.core.exceptions import ResourceNotFound
from app.jobs import service


def test_status_not_received():
    text = service.material_status_text(10, 6, 6, None, date(2000,1,1))
    assert text.startswith("4 not received from supplier")
    assert "late" in text


def test_status_still_at_warehouse():
    text = service.material_status_text(10, 10, 7, None, None)
    assert text == "3 still at warehouse, not delivered to site"


def test_status_missing_on_site():
    text = service.material_status_text(40, 40, 40, 38, None)
    assert text == "2 missing on site: delivered 40, found 38"


def test_status_complete():
    text = service.material_status_text(12, 12,12, 12, None)
    assert text == "complete"


# Define a test to raise ResourceNotFound if a given job name does not match
# Here monkeypatch is used to substitute real dependencies such as api's, databases, etc with fake ones 
# for testing purposes, once testes are done it automatically undoes all modifications
def test_find_job_unknown_name_raises(monkeypatch):
    def fake_query(statement):
        return [{"Id": "1", "DisplayName": "Smith Residence", "Job": True}]
    monkeypatch.setattr(quickbooks_client, "query", fake_query)
    with pytest.raises(ResourceNotFound):
        service.find_job("Nobody Residence")


