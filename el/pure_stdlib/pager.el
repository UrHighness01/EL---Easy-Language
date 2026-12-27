# Pure EL Pager Module — pagination utilities

def page_info(total, page, per_page=20):
    t = int(total)
    p = int(page)
    pp = int(per_page)
    total_pages = (t + pp - 1) // pp if pp > 0 else 1
    if total_pages < 1:
        total_pages = 1
    if p < 1:
        p = 1
    if p > total_pages:
        p = total_pages
    start = (p - 1) * pp
    end = start + pp
    if end > t:
        end = t
    return {"page": p, "per_page": pp, "total": t, "total_pages": total_pages, "start": start, "end": end, "has_prev": p > 1, "has_next": p < total_pages}

def pages(total, per_page=20):
    t = int(total)
    pp = int(per_page)
    tp = (t + pp - 1) // pp if pp > 0 else 1
    if tp < 1:
        tp = 1
    result = []
    i = 1
    while i <= tp:
        result = append(result, page_info(t, i, pp))
        i = i + 1
    return result

def window(total, page, per_page=20, window_size=5):
    info = page_info(total, page, per_page)
    tp = info["total_pages"]
    ws = int(window_size)
    half = ws // 2
    start_page = info["page"] - half
    if start_page < 1:
        start_page = 1
    end_page = start_page + ws - 1
    if end_page > tp:
        end_page = tp
        start_page = end_page - ws + 1
        if start_page < 1:
            start_page = 1
    result = []
    i = start_page
    while i <= end_page:
        result = append(result, i)
        i = i + 1
    result["_start"] = start_page
    result["_end"] = end_page
    return result

def offset(page, per_page=20):
    return (int(page) - 1) * int(per_page)

def prev_page(page):
    p = int(page) - 1
    if p < 1:
        return 1
    return p

def next_page(page, total_pages):
    p = int(page) + 1
    if p > int(total_pages):
        return int(total_pages)
    return p
