"""Server-side SVG charts. Colours come from CSS classes that use the rose variables in base.css."""
from markupsafe import Markup, escape


def bar_chart_svg(labels, values, title="Chart"):
    """Return an inline SVG bar chart (safe to print with {{ chart }} in a template)."""
    count = len(values)
    if count == 0:
        return Markup('<p class="muted">No data yet.</p>')
    bar_w, gap, left, right, top, bottom, plot_h = 34, 16, 16, 16, 28, 34, 120
    width = left + right + count * bar_w + (count - 1) * gap
    height = top + plot_h + bottom
    vmax = max(max(values), 1)
    base_y = top + plot_h
    parts = [
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape(title)}" preserveAspectRatio="xMidYMid meet">',
        f'<line class="chart-axis" x1="{left}" y1="{base_y}" x2="{width - right}" y2="{base_y}"/>',
    ]
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + i * (bar_w + gap)
        bar_h = (value / vmax) * plot_h
        y = base_y - bar_h
        css = "chart-bar chart-bar-top" if value == vmax and value > 0 else "chart-bar"
        centre = x + bar_w / 2
        parts.append(
            f'<rect class="{css}" x="{x}" y="{y:.1f}" width="{bar_w}" height="{bar_h:.1f}" rx="6"/>'
        )
        parts.append(
            f'<text class="chart-value" x="{centre}" y="{y - 6:.1f}" text-anchor="middle">{value:g}</text>'
        )
        parts.append(
            f'<text class="chart-label" x="{centre}" y="{base_y + 20}" text-anchor="middle">{escape(label)}</text>'
        )
    parts.append("</svg>")
    return Markup("".join(parts))
