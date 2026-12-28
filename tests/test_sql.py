from conftest import ride

from mobility_metrics import warehouse


def test_each_cleaning_rule_removes_the_right_ride(make_warehouse):
    con = make_warehouse(
        [
            ride("good", "2023-12-04 08:00:00", "2023-12-04 08:10:00"),
            ride("good", "2023-12-04 08:00:00", "2023-12-04 08:10:00"),
            ride("short", "2023-12-04 08:00:00", "2023-12-04 08:00:59"),
            ride("long", "2023-12-04 08:00:00", "2023-12-04 11:00:01"),
            ride("nowhere", "2023-12-04 08:00:00", "2023-12-04 08:10:00", destination=""),
            ride("manhattan", "2023-12-04 08:00:00", "2023-12-04 08:10:00", destination="6140.05"),
        ]
    )
    audit = warehouse.query(con, "cleaning_audit").set_index("outcome")["rides"].to_dict()
    assert audit == {
        "kept": 1,
        "duplicate ride id": 1,
        "shorter than 1 minute": 1,
        "longer than 3 hours": 1,
        "missing station": 1,
        "outside the two cities": 1,
    }


def test_morning_need_is_the_deepest_shortfall(make_warehouse):
    # JC001 loses two bikes, gets one back, then loses one more: never more than 2 short.
    con = make_warehouse(
        [
            ride("a", "2023-12-04 07:00:00", "2023-12-04 07:20:00"),
            ride("b", "2023-12-04 07:05:00", "2023-12-04 07:30:00"),
            ride("c", "2023-12-04 07:40:00", "2023-12-04 07:50:00", "HB001", "JC001"),
            ride("d", "2023-12-04 08:00:00", "2023-12-04 08:10:00"),
        ]
    )
    need = warehouse.query(con, "morning_need").set_index("station_id")["bikes_needed"]
    assert need["JC001"] == 2
    assert need["HB001"] == 0


def test_hourly_demand_fills_quiet_hours_with_zero(make_warehouse):
    con = make_warehouse([ride("a", "2023-12-04 07:00:00", "2023-12-04 07:20:00")])
    hourly = warehouse.hourly_demand(con)
    assert hourly["2023-12-04 07:00"] == 1
    assert hourly.sum() == 1
    assert len(hourly) == 1096 * 24
