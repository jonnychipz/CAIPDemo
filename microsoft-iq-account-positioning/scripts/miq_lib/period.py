"""Reporting period, derived from the last closed month. The fiscal year runs July to June."""
MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MNL = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def add(ym, n):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + n
    y += m // 12
    m %= 12
    return '%04d-%02d' % (y, m + 1)


def fy_start(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return '%04d-07' % (y if m >= 7 else y - 1)


def fy_label(start):
    return 'FY%02d' % ((int(start[:4]) + 1) % 100)


def span(a, b):
    out = []
    while a <= b:
        out.append(a)
        a = add(a, 1)
    return out


def my(ym):
    return '%s-%s' % (MN[int(ym[5:7]) - 1], ym[2:4])


def make(last_closed):
    """last_closed = 'YYYY-MM' of the last closed month. -> every date the pulls and the page need."""
    fys = fy_start(last_closed)
    fye = '%04d-06' % (int(fys[:4]) + 1)
    op = add(last_closed, 1)
    return {
        'last': last_closed, 'months': span(add(last_closed, -12), last_closed), 'fy': fy_label(fys), 'fyStart': fys, 'fyEnd': fye,
        'open': op, 'fwdMonths': span(op, fye), 'ytdMonths': span(fys, last_closed),
        'packMonths': span(add(last_closed, -3), op),            # the last 4 closed months, then the open month
        'csSince': '%04d-07-01' % (int(fys[:4]) - 1),            # Copilot Studio opportunities created since the start of the prior fiscal year
        'renewBy': '%04d-12' % (int(last_closed[:4]) + 1),       # a MACC ending by the end of the next calendar year counts as renewing
    }
