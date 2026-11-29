function formatMetric(report) {
    return report.results.length ? text(report.results[0].liters) + ' L' : '—';
}
function renderCandidate(row, index, report) {
    const period = element('button', null, 'water-window candidate');
    period.type = 'button';
    const scale = Math.max(1, ...report.results.map(item => Number(item.liters || 0)));
    const mark = element('span', null, 'water-meter');
    mark.style.setProperty('--fill', 100 * Number(row.liters || 0) / scale + '%');
    const moment = value => String(value || '—').replace('T', ' ').replace(/:(\d{2})(?:\.\d+)?[+-]\d{2}:\d{2}$/, ':$1');
    period.append(element('strong', row.zone || row.title), element('span', moment(row.starts_at)),
        element('span', moment(row.ends_at)), mark, element('b', text(row.liters) + ' L'));
    return period;
}
function describeCandidate(row) {
    return fieldTable(row, new Set(['title']));
}
