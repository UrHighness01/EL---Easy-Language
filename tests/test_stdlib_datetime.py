"""
Tests for stdlib.datetime module

Tests all date and time operations including creation, parsing, formatting,
arithmetic, comparison, and timezone handling.
"""

import pytest
import datetime as dt
from zoneinfo import ZoneInfo
import time as _time
from unittest.mock import patch

# Import the module to test
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from el.stdlib import datetime


class TestCurrentDateTime:
    """Test current date/time functions."""

    def test_now_local(self):
        """Test getting current local time."""
        result = datetime.now()
        assert isinstance(result, dt.datetime)
        # Should be close to actual time (within 1 second)
        assert abs((result - dt.datetime.now()).total_seconds()) < 1

    def test_now_with_timezone(self):
        """Test getting current time in specific timezone."""
        result = datetime.now('UTC')
        assert isinstance(result, dt.datetime)
        assert result.tzinfo == ZoneInfo('UTC')

    def test_today(self):
        """Test getting today's date."""
        result = datetime.today()
        assert isinstance(result, dt.date)
        assert result == dt.date.today()

    def test_timestamp(self):
        """Test getting current timestamp."""
        before = _time.time()
        result = datetime.timestamp()
        after = _time.time()
        assert before <= result <= after

    def test_timestamp_ms(self):
        """Test getting current timestamp in milliseconds."""
        result = datetime.timestamp_ms()
        assert isinstance(result, int)
        assert result > 1700000000000  # After 2023


class TestCreation:
    """Test date/datetime creation functions."""

    def test_date(self):
        """Test creating a date."""
        result = datetime.date(2025, 10, 7)
        assert result == dt.date(2025, 10, 7)

    def test_datetime_minimal(self):
        """Test creating datetime with minimal parameters."""
        result = datetime.datetime(2025, 10, 7)
        assert result == dt.datetime(2025, 10, 7, 0, 0, 0)

    def test_datetime_full(self):
        """Test creating datetime with all parameters."""
        result = datetime.datetime(2025, 10, 7, 14, 30, 45, 123456)
        expected = dt.datetime(2025, 10, 7, 14, 30, 45, 123456)
        assert result == expected

    def test_datetime_with_timezone(self):
        """Test creating datetime with timezone."""
        result = datetime.datetime(2025, 10, 7, 14, 30, timezone='UTC')
        assert result.tzinfo == ZoneInfo('UTC')

    def test_from_timestamp(self):
        """Test creating datetime from timestamp."""
        ts = 1728318600  # 2024-10-07 18:30:00 UTC
        result = datetime.from_timestamp(ts)
        assert isinstance(result, dt.datetime)

    def test_from_timestamp_with_timezone(self):
        """Test creating datetime from timestamp with timezone."""
        ts = 1728318600
        result = datetime.from_timestamp(ts, 'UTC')
        assert result.tzinfo == ZoneInfo('UTC')


class TestParsingFormatting:
    """Test parsing and formatting functions."""

    def test_parse_default_format(self):
        """Test parsing with default format."""
        result = datetime.parse("2025-10-07 14:30:45")
        expected = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert result == expected

    def test_parse_custom_format(self):
        """Test parsing with custom format."""
        result = datetime.parse("10/07/2025", "%m/%d/%Y")
        expected = dt.datetime(2025, 10, 7)
        assert result == expected

    def test_parse_iso_date(self):
        """Test parsing ISO date format."""
        result = datetime.parse("2025-10-07", "%Y-%m-%d")
        expected = dt.datetime(2025, 10, 7)
        assert result == expected

    def test_format_default(self):
        """Test formatting with default format."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        result = datetime.format(dt_obj)
        assert result == "2025-10-07 14:30:45"

    def test_format_custom(self):
        """Test formatting with custom format."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        result = datetime.format(dt_obj, "%m/%d/%Y")
        assert result == "10/07/2025"

    def test_format_date(self):
        """Test formatting a date object."""
        date_obj = dt.date(2025, 10, 7)
        result = datetime.format(date_obj, "%Y-%m-%d")
        assert result == "2025-10-07"

    def test_isoformat_datetime(self):
        """Test ISO format for datetime."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        result = datetime.isoformat(dt_obj)
        assert result == "2025-10-07T14:30:45"

    def test_isoformat_date(self):
        """Test ISO format for date."""
        date_obj = dt.date(2025, 10, 7)
        result = datetime.isoformat(date_obj)
        assert result == "2025-10-07"


class TestArithmetic:
    """Test date arithmetic functions."""

    def test_add_days_positive(self):
        """Test adding days."""
        date_obj = dt.date(2025, 10, 7)
        result = datetime.add_days(date_obj, 5)
        assert result == dt.date(2025, 10, 12)

    def test_add_days_negative(self):
        """Test subtracting days."""
        date_obj = dt.date(2025, 10, 7)
        result = datetime.add_days(date_obj, -3)
        assert result == dt.date(2025, 10, 4)

    def test_add_hours(self):
        """Test adding hours."""
        dt_obj = dt.datetime(2025, 10, 7, 10, 0)
        result = datetime.add_hours(dt_obj, 5)
        assert result == dt.datetime(2025, 10, 7, 15, 0)

    def test_add_minutes(self):
        """Test adding minutes."""
        dt_obj = dt.datetime(2025, 10, 7, 10, 0)
        result = datetime.add_minutes(dt_obj, 30)
        assert result == dt.datetime(2025, 10, 7, 10, 30)

    def test_add_seconds(self):
        """Test adding seconds."""
        dt_obj = dt.datetime(2025, 10, 7, 10, 0, 0)
        result = datetime.add_seconds(dt_obj, 90)
        assert result == dt.datetime(2025, 10, 7, 10, 1, 30)

    def test_add_combined(self):
        """Test adding multiple time units."""
        dt_obj = dt.datetime(2025, 10, 7, 10, 0)
        result = datetime.add(dt_obj, days=1, hours=2, minutes=30)
        expected = dt.datetime(2025, 10, 8, 12, 30)
        assert result == expected

    def test_add_weeks(self):
        """Test adding weeks."""
        date_obj = dt.date(2025, 10, 7)
        result = datetime.add(date_obj, weeks=2)
        assert result == dt.date(2025, 10, 21)

    def test_diff(self):
        """Test calculating difference."""
        dt1 = dt.datetime(2025, 10, 10, 12, 0)
        dt2 = dt.datetime(2025, 10, 7, 10, 0)
        result = datetime.diff(dt1, dt2)
        assert isinstance(result, dt.timedelta)
        assert result.days == 3
        assert result.seconds == 7200  # 2 hours

    def test_diff_days(self):
        """Test calculating difference in days."""
        dt1 = dt.date(2025, 10, 10)
        dt2 = dt.date(2025, 10, 7)
        result = datetime.diff_days(dt1, dt2)
        assert result == 3

    def test_diff_seconds(self):
        """Test calculating difference in seconds."""
        dt1 = dt.datetime(2025, 10, 7, 12, 0)
        dt2 = dt.datetime(2025, 10, 7, 10, 0)
        result = datetime.diff_seconds(dt1, dt2)
        assert result == 7200  # 2 hours


class TestComparison:
    """Test date/time comparison functions."""

    def test_is_before_true(self):
        """Test is_before when true."""
        dt1 = dt.date(2025, 10, 7)
        dt2 = dt.date(2025, 10, 10)
        assert datetime.is_before(dt1, dt2) is True

    def test_is_before_false(self):
        """Test is_before when false."""
        dt1 = dt.date(2025, 10, 10)
        dt2 = dt.date(2025, 10, 7)
        assert datetime.is_before(dt1, dt2) is False

    def test_is_after_true(self):
        """Test is_after when true."""
        dt1 = dt.date(2025, 10, 10)
        dt2 = dt.date(2025, 10, 7)
        assert datetime.is_after(dt1, dt2) is True

    def test_is_after_false(self):
        """Test is_after when false."""
        dt1 = dt.date(2025, 10, 7)
        dt2 = dt.date(2025, 10, 10)
        assert datetime.is_after(dt1, dt2) is False

    def test_is_between_inclusive(self):
        """Test is_between with inclusive bounds."""
        dt_obj = dt.date(2025, 10, 8)
        start = dt.date(2025, 10, 7)
        end = dt.date(2025, 10, 10)
        assert datetime.is_between(dt_obj, start, end) is True

    def test_is_between_boundary(self):
        """Test is_between on boundary."""
        dt_obj = dt.date(2025, 10, 7)
        start = dt.date(2025, 10, 7)
        end = dt.date(2025, 10, 10)
        assert datetime.is_between(dt_obj, start, end, inclusive=True) is True
        assert datetime.is_between(dt_obj, start, end, inclusive=False) is False

    def test_is_between_outside(self):
        """Test is_between outside range."""
        dt_obj = dt.date(2025, 10, 15)
        start = dt.date(2025, 10, 7)
        end = dt.date(2025, 10, 10)
        assert datetime.is_between(dt_obj, start, end) is False


class TestComponents:
    """Test component extraction functions."""

    def test_year(self):
        """Test extracting year."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert datetime.year(dt_obj) == 2025

    def test_month(self):
        """Test extracting month."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert datetime.month(dt_obj) == 10

    def test_day(self):
        """Test extracting day."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert datetime.day(dt_obj) == 7

    def test_hour(self):
        """Test extracting hour."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert datetime.hour(dt_obj) == 14

    def test_minute(self):
        """Test extracting minute."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert datetime.minute(dt_obj) == 30

    def test_second(self):
        """Test extracting second."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45)
        assert datetime.second(dt_obj) == 45

    def test_weekday(self):
        """Test getting weekday number."""
        # October 7, 2025 is a Tuesday (1)
        dt_obj = dt.date(2025, 10, 7)
        assert datetime.weekday(dt_obj) == 1

    def test_weekday_name(self):
        """Test getting weekday name."""
        dt_obj = dt.date(2025, 10, 7)  # Tuesday
        assert datetime.weekday_name(dt_obj) == "Tuesday"

    def test_month_name(self):
        """Test getting month name."""
        dt_obj = dt.date(2025, 10, 7)
        assert datetime.month_name(dt_obj) == "October"


class TestTimezone:
    """Test timezone functions."""

    def test_timezones_list(self):
        """Test getting timezone list."""
        result = datetime.timezones()
        assert isinstance(result, list)
        assert 'UTC' in result
        assert 'America/New_York' in result

    def test_to_timezone(self):
        """Test converting to different timezone."""
        # Create UTC time
        utc_time = dt.datetime(2025, 10, 7, 12, 0, tzinfo=ZoneInfo('UTC'))
        # Convert to New York time (UTC-4 in October)
        ny_time = datetime.to_timezone(utc_time, 'America/New_York')
        assert ny_time.hour == 8  # 12 - 4
        assert ny_time.tzinfo == ZoneInfo('America/New_York')

    def test_to_utc(self):
        """Test converting to UTC."""
        # Create New York time
        ny_time = dt.datetime(2025, 10, 7, 8, 0, tzinfo=ZoneInfo('America/New_York'))
        # Convert to UTC
        utc_time = datetime.to_utc(ny_time)
        assert utc_time.hour == 12  # 8 + 4
        assert utc_time.tzinfo == ZoneInfo('UTC')


class TestCalendar:
    """Test calendar functions."""

    def test_is_leap_year_true(self):
        """Test leap year detection (true)."""
        assert datetime.is_leap_year(2024) is True
        assert datetime.is_leap_year(2000) is True

    def test_is_leap_year_false(self):
        """Test leap year detection (false)."""
        assert datetime.is_leap_year(2025) is False
        assert datetime.is_leap_year(1900) is False

    def test_days_in_month_regular(self):
        """Test days in month for regular months."""
        assert datetime.days_in_month(2025, 1) == 31  # January
        assert datetime.days_in_month(2025, 4) == 30  # April

    def test_days_in_month_february_regular(self):
        """Test days in February (non-leap year)."""
        assert datetime.days_in_month(2025, 2) == 28

    def test_days_in_month_february_leap(self):
        """Test days in February (leap year)."""
        assert datetime.days_in_month(2024, 2) == 29

    def test_month_calendar(self):
        """Test getting month calendar."""
        result = datetime.month_calendar(2025, 10)
        assert isinstance(result, list)
        assert len(result) >= 4  # At least 4 weeks
        # October 2025 starts on Wednesday (day 1 is 3rd element)
        assert result[0][2] == 1


class TestUtility:
    """Test utility functions."""

    def test_sleep(self):
        """Test sleep function."""
        start = _time.time()
        datetime.sleep(0.1)
        elapsed = _time.time() - start
        assert 0.1 <= elapsed < 0.2  # Should be close to 0.1s

    def test_to_dict_date(self):
        """Test converting date to dict."""
        date_obj = dt.date(2025, 10, 7)
        result = datetime.to_dict(date_obj)
        assert result == {'year': 2025, 'month': 10, 'day': 7}

    def test_to_dict_datetime(self):
        """Test converting datetime to dict."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, 45, 123456)
        result = datetime.to_dict(dt_obj)
        expected = {
            'year': 2025,
            'month': 10,
            'day': 7,
            'hour': 14,
            'minute': 30,
            'second': 45,
            'microsecond': 123456
        }
        assert result == expected

    def test_to_dict_datetime_with_timezone(self):
        """Test converting datetime with timezone to dict."""
        dt_obj = dt.datetime(2025, 10, 7, 14, 30, tzinfo=ZoneInfo('UTC'))
        result = datetime.to_dict(dt_obj)
        assert result['timezone'] == 'UTC'


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_add_days_across_month_boundary(self):
        """Test adding days across month boundary."""
        date_obj = dt.date(2025, 10, 30)
        result = datetime.add_days(date_obj, 5)
        assert result == dt.date(2025, 11, 4)

    def test_add_days_across_year_boundary(self):
        """Test adding days across year boundary."""
        date_obj = dt.date(2025, 12, 30)
        result = datetime.add_days(date_obj, 5)
        assert result == dt.date(2026, 1, 4)

    def test_diff_negative(self):
        """Test difference when dt1 < dt2."""
        dt1 = dt.date(2025, 10, 7)
        dt2 = dt.date(2025, 10, 10)
        result = datetime.diff_days(dt1, dt2)
        assert result == -3

    def test_parse_invalid_format(self):
        """Test parsing with invalid format raises error."""
        with pytest.raises(ValueError):
            datetime.parse("invalid date", "%Y-%m-%d")

    def test_invalid_timezone(self):
        """Test invalid timezone raises error."""
        with pytest.raises(Exception):  # ZoneInfoNotFoundError in Python 3.9+
            datetime.now('Invalid/Timezone')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])


def test_module_constants_and_tzinfo_class():
    """datetime.tzinfo/MINYEAR/MAXYEAR/UTC were missing from the EL
    datetime wrapper ("Attribute ... not found")."""
    assert datetime.tzinfo is dt.tzinfo
    assert datetime.MINYEAR == dt.MINYEAR
    assert datetime.MAXYEAR == dt.MAXYEAR
    assert datetime.UTC == dt.timezone.utc
