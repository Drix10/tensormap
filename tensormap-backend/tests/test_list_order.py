"""The paged lists need a unique order, or rows can repeat or go missing between pages."""

import uuid
from datetime import datetime

import pytest

from app.models import DataFile, ModelBasic, Project
from app.services.data_upload import get_all_files_service
from app.services.deep_learning import get_available_model_list, get_training_history_service
from app.services.project import get_all_projects_service

SAME_TIME = datetime(2026, 1, 1)
# Starting with a letter: SQLite reads an all-digit UUID back as a number.
UUIDS = [uuid.UUID(f"{c}0000000-0000-4000-8000-000000000000") for c in "caebd"]


def _page_through(service, db, key):
    ids = []
    for offset in (0, 2, 4):
        body, status = service(db, offset=offset, limit=2)
        assert status == 200
        ids += [str(row[key]) for row in body["data"]]
    return ids


@pytest.mark.parametrize(
    ("service", "key", "make_row", "row_ids", "newest_first"),
    [
        (
            get_all_files_service,
            "file_id",
            lambda i: DataFile(id=i, file_name="a.zip", file_type="zip", disk_name=f"{i}.zip", created_on=SAME_TIME),
            UUIDS,
            False,
        ),
        (
            get_all_projects_service,
            "id",
            lambda i: Project(id=i, name=f"p{i}", created_on=SAME_TIME, updated_on=SAME_TIME),
            UUIDS,
            False,
        ),
        (
            get_available_model_list,
            "id",
            lambda i: ModelBasic(id=i, model_name=f"m{i}", created_on=SAME_TIME),
            [3, 1, 5, 2, 4],
            True,
        ),
        (
            get_training_history_service,
            "id",
            lambda i: ModelBasic(id=i, model_name=f"m{i}", created_on=SAME_TIME),
            [3, 1, 5, 2, 4],
            True,
        ),
    ],
    ids=["files", "projects", "models", "history"],
)
def test_rows_with_the_same_time_are_ordered_by_id(db_session, service, key, make_row, row_ids, newest_first):
    db_session.add_all([make_row(row_id) for row_id in row_ids])
    db_session.commit()
    assert _page_through(service, db_session, key) == [str(i) for i in sorted(row_ids, reverse=newest_first)]
