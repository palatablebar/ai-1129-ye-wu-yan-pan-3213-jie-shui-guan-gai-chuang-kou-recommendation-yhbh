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
    const tag = row.borrowed ? element('em', '邻区借用', 'borrow-tag') : null;
    period.append(element('strong', row.zone || row.title), element('span', moment(row.starts_at)),
        element('span', moment(row.ends_at)), mark, element('b', text(row.liters) + ' L'));
    if (tag) period.append(tag);
    return period;
}
function describeCandidate(row) {
    const list = fieldTable(row, new Set(['title']));
    const basis = element('p', row.basis || row.fit_method || '', 'basis-note');
    list.prepend(basis);
    return list;
}
function renderBasisAudit(report) {
    const casebook = report.stages.soil_casebook || {};
    const agenda = report.stages.irrigation_agenda || {};
    const wrap = element('div', null, 'basis-audit');

    const fit = element('section', null, 'audit-block');
    fit.append(element('h4', '各地块安全投水量依据'));
    for (const rec of casebook.recommendations || []) {
        const line = element('p', null, 'basis-line');
        line.append(element('strong', rec.zone), element('span', rec.method),
                    element('span', `上限 ${number.format(rec.safe_cap_mm)} 毫米`),
                    element('span', rec.borrowed ? '邻区借用（已折扣）' : '本区实测'));
        line.title = rec.basis || '';
        fit.append(line);
    }
    wrap.append(fit);

    const excluded = element('section', null, 'audit-block');
    excluded.append(element('h4', `未计入当班训练的样本 · ${(casebook.excluded_samples || []).length}`));
    for (const row of casebook.excluded_samples || []) {
        const line = element('p', null, 'basis-line excluded');
        line.append(element('strong', row.zone), element('span', row.id), element('span', row.reason));
        excluded.append(line);
    }
    if (!(casebook.excluded_samples || []).length) excluded.append(element('p', '无排除样本。', 'empty'));
    wrap.append(excluded);

    const rejected = element('section', null, 'audit-block');
    rejected.append(element('h4', `未占班次的地块/窗口 · ${(agenda.rejected_windows || []).length}`));
    for (const row of agenda.rejected_windows || []) {
        const line = element('p', null, 'basis-line excluded');
        line.append(element('strong', row.zone), element('span', row.outlet),
                    element('span', `${row.reason}（可投 ${text(row.window_capacity_liters)} 升 < 最小 ${text(row.min_cycle_liters)} 升）`));
        rejected.append(line);
    }
    if (!(agenda.rejected_windows || []).length) rejected.append(element('p', '无被剔除窗口。', 'empty'));
    wrap.append(rejected);

    const shift = element('section', null, 'audit-block');
    shift.append(element('h4', '实际班次（按安全上限重排）'));
    for (const row of agenda.shift_order || []) {
        const line = element('p', null, 'basis-line');
        line.append(element('strong', row.zone), element('span', row.outlet),
                    element('span', `上限 ${text(row.safe_cap_liters)} 升 → 实投 ${text(row.liters)} 升`),
                    element('span', row.borrowed ? '借用剂量' : row.fit_method));
        shift.append(line);
    }
    if (!(agenda.shift_order || []).length) shift.append(element('p', document.body.dataset.empty, 'empty'));
    wrap.append(shift);
    return wrap;
}
