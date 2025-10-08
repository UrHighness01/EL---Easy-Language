# Demonstration of pure stdlib datetime overlay

print('is_leap_year(2000) =', is_leap_year(2000))
print('is_leap_year(1900) =', is_leap_year(1900))
print('days_in_month(2024, 2) =', days_in_month(2024, 2))

ord = ymd_to_ordinal(2025, 10, 7)
print('ymd_to_ordinal(2025,10,7) =', ord)
print('ordinal_to_ymd(ord) =', ordinal_to_ymd(ord))

iso = iso_date(2025, 10, 7)
print('iso_date(2025,10,7) =', iso)
print('parse_iso_date(iso) =', parse_iso_date(iso))
print('weekday(2025,10,7) =', weekday(2025, 10, 7))
print('isoweekday(2025,10,7) =', isoweekday(2025, 10, 7))
print('iso_year(2025,10,7) =', iso_year(2025, 10, 7))
print('iso_week(2025,10,7) =', iso_week(2025, 10, 7))
print('iso_weekdate(2025,10,7) =', iso_weekdate(2025, 10, 7))

print('compare_ymd(2025-10-07, 2025-10-06) =', compare_ymd(2025,10,7, 2025,10,6))
print('compare_ymd(2025-10-07, 2025-10-07) =', compare_ymd(2025,10,7, 2025,10,7))
print('in_range_ymd(2025-10-07, 2025-10-01..2025-10-31) =', in_range_ymd(2025,10,7, 2025,10,1, 2025,10,31))
print('date_add_ymd(2025-10-07, +30) =', date_add_ymd(2025,10,7, 30))
print('date_diff_ymd(2025-10-07, 2025-10-01) =', date_diff_ymd(2025,10,1, 2025,10,7))
print('iso_year_start_ordinal(2025) =', iso_year_start_ordinal(2025))
print('iso_year_end_ordinal(2025) =', iso_year_end_ordinal(2025))
print('iso_week_start_ymd(2025,10,7) =', iso_week_start_ymd(2025,10,7))
print('iso_week_end_ymd(2025,10,7) =', iso_week_end_ymd(2025,10,7))
print('date_range_ymd(2025-10-01..2025-10-03) =', date_range_ymd(2025,10,1, 2025,10,3))
