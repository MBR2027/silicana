const h = React.createElement;
async function api(path, init) {
    const response = await fetch(path, { ...init, headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) } });
    const data = await response.json().catch(() => ({ detail: 'Invalid JSON response' }));
    if (!response.ok)
        throw new Error(typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail));
    return data;
}
function text(tag, className, children, props = {}) { return h(tag, { className, ...props }, children); }
const short = (s, n = 14) => s ? `${s.slice(0, n)}…` : '';
function badge(value) { return text('span', 'chip', value); }
class Studio extends React.Component {
    constructor(props) {
        super(props);
        this.state = { sds: null, selected: '', search: '', selectedTab: 'scope', proposedValue: '', rationale: '', proposalKind: 'node.name', proposals: [], events: [], busy: false, error: '', notice: '', scope: null, e1: null, e1Trace: null, g4Session: null, g4Next: null, g4Draft: '', reviewResponses: {} };
        this.choose = this.choose.bind(this);
        this.submit = this.submit.bind(this);
        this.prepareSdsCandidate = this.prepareSdsCandidate.bind(this);
        this.prepareRequirementReview = this.prepareRequirementReview.bind(this);
        this.submitRequirementClarification = this.submitRequirementClarification.bind(this);
        this.load = this.load.bind(this);
        this.startG4 = this.startG4.bind(this);
        this.submitG4 = this.submitG4.bind(this);
    }
    componentDidMount() { this.load(); }
    async load() {
        this.setState({ busy: true, error: '' });
        try {
            const [sds, proposals, events, e1, e1Trace, sessions] = await Promise.all([
                api('/api/v1/projects/sw1/sds'), api('/api/v1/projects/sw1/proposals'), api('/api/v1/projects/sw1/events'), api('/api/v1/projects/sw1/e1/research'), api('/api/v1/projects/sw1/e1/traceability'), api('/api/v1/projects/sw1/progressive/sessions')
            ]);
            const selected = this.state.selected || (sds.nodes.find((n) => n.id === 'SUBSYS:INGRESS')?.id ?? sds.nodes[0].id);
            let g4Session = null, g4Next = null;
            if (sessions.length) {
                g4Session = await api('/api/v1/projects/sw1/progressive/sessions/' + sessions[0].session_id);
                g4Next = await api('/api/v1/projects/sw1/progressive/sessions/' + sessions[0].session_id + '/next');
            }
            this.setState({ sds, proposals, events, e1, e1Trace, g4Session, g4Next, busy: false, selected }, () => this.choose(selected, false));
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    async choose(selected, resetNotice = true) {
        const n = this.state.sds?.nodes.find(n => n.id === selected);
        this.setState({ selected, proposedValue: this.state.proposalKind === 'node.name' ? (n?.name ?? '') : '', rationale: '', scope: null, ...(resetNotice ? { notice: '', error: '' } : {}) });
        try {
            const scope = await api('/api/v1/projects/sw1/scopes/' + encodeURIComponent(selected));
            if (this.state.selected === selected)
                this.setState({ scope });
        }
        catch (e) {
            this.setState({ error: e.message });
        }
    }
    async submit(ev) {
        ev.preventDefault();
        if (!this.state.sds || !this.state.selected)
            return;
        this.setState({ busy: true, notice: '', error: '' });
        try {
            const result = await api('/api/v1/projects/sw1/proposals', { method: 'POST', body: JSON.stringify({
                    parent_engineering_digest: this.state.sds.engineering_digest, scope_id: this.state.selected,
                    field_path: this.state.proposalKind, proposed_value: this.state.proposedValue, rationale: this.state.rationale
                }) });
            const [proposals, events] = await Promise.all([api('/api/v1/projects/sw1/proposals'), api('/api/v1/projects/sw1/events'), api('/api/v1/projects/sw1/e1/research'), api('/api/v1/projects/sw1/e1/traceability')]);
            this.setState({ busy: false, proposals, events, rationale: '', selectedTab: 'history',
                notice: `Research proposal ${result.id} saved (${result.status}). Canonical SDS unchanged.` });
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    async prepareSdsCandidate(sourceId) {
        if (this.state.busy)
            return;
        this.setState({ busy: true, notice: '', error: '' });
        try {
            const response = await api('/api/v1/projects/sw1/proposals/' + encodeURIComponent(sourceId) + '/sds-candidate', { method: 'POST' });
            const [proposals, events] = await Promise.all([
                api('/api/v1/projects/sw1/proposals'), api('/api/v1/projects/sw1/events')
            ]);
            this.setState({ busy: false, proposals, events,
                notice: `SDS research candidate ${response.id} ${response.already_prepared ? 'was already prepared' : 'created'} (${response.status}). See linked candidate under the source requirement. No semantic qualification, approval or parent modification.` });
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    async prepareRequirementReview(candidateId) {
        if (this.state.busy)
            return;
        this.setState({ busy: true, notice: '', error: '' });
        try {
            const response = await api('/api/v1/projects/sw1/proposals/' + encodeURIComponent(candidateId) + '/requirement-review', { method: 'POST' });
            const [proposals, events] = await Promise.all([
                api('/api/v1/projects/sw1/proposals'), api('/api/v1/projects/sw1/events')
            ]);
            this.setState({ busy: false, proposals, events,
                notice: `Advisory review ${response.id} ${response.already_prepared ? 'already exists' : 'recorded'}. Findings require human clarification; no SDS qualification or approval.` });
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    async submitRequirementClarification(reportId) {
        const clarification_text = (this.state.reviewResponses[reportId] || '').trim();
        if (this.state.busy || !clarification_text)
            return;
        this.setState({ busy: true, notice: '', error: '' });
        try {
            const result = await api('/api/v1/projects/sw1/proposals/' + encodeURIComponent(reportId) + '/review-response', {
                method: 'POST', body: JSON.stringify({ clarification_text })
            });
            const [proposals, events] = await Promise.all([
                api('/api/v1/projects/sw1/proposals'), api('/api/v1/projects/sw1/events')
            ]);
            const reviewResponses = { ...this.state.reviewResponses };
            delete reviewResponses[reportId];
            this.setState({ busy: false, proposals, events, reviewResponses,
                notice: `Clarification ${result.id} recorded as advisory evidence only. No requirement approved or written to SDS.` });
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    renderQualificationReport(report, related) {
        const review = report.record.review || {};
        const responses = related.filter(p => p.record.field_path === 'research.requirement_review_response' && p.record.report_id === report.id);
        return h('div', { className: 'event', key: report.id, 'data-qualification-report-id': report.id }, [
            text('p', 'section-kicker', 'Requirement qualification — ADVISORY ONLY'),
            text('p', 'tiny', `Report ${report.id} · Reviewer ${report.record.reviewer_identity || 'UNREVIEWED'}`),
            text('p', 'tiny', `Source note ${report.record.source_note_id} · Candidate ${report.record.candidate_id}`),
            text('p', 'tiny', `Candidate snapshot SHA-256: ${report.record.candidate_snapshot_sha256}`),
            text('p', 'tiny', `Pinned SDS: ${short(report.record.sds_parent_engineering_digest || '', 22)} · Authority NONE`),
            badge('NOT SEMANTICALLY QUALIFIED'),
            text('p', 'tiny', 'Automated observations identify only literal source wording and the pinned SDS scope. They do not resolve engineering ambiguity.'),
            ...(review.findings || []).map((f) => h('div', { className: 'tiny', key: f.key, 'data-finding-key': f.key }, [
                text('strong', '', `${f.key.replace(/_/g, ' ')} — ${f.state}`),
                f.question ? text('p', 'tiny', f.question) : text('p', 'tiny', f.basis || '')
            ])),
            h('label', { className: 'field', key: 'clarification' }, [
                text('span', 'field-label', 'Scoped human clarification (research evidence only)'),
                h('textarea', { rows: 3, maxLength: 2000, value: this.state.reviewResponses[report.id] || '',
                    onChange: (e) => this.setState({ reviewResponses: { ...this.state.reviewResponses, [report.id]: e.target.value } }),
                    placeholder: 'Record a question or a proposed clarification. This does not approve or modify the SDS.' })
            ]),
            h('button', { className: 'secondary small', key: 'save', disabled: this.state.busy || !(this.state.reviewResponses[report.id] || '').trim(),
                onClick: () => this.submitRequirementClarification(report.id) }, 'Record scoped clarification (no approval)'),
            ...responses.map(r => text('p', 'tiny', `Advisory response ${r.id}: ${r.record.proposed_value}`, { key: r.id, 'data-clarification-id': r.id }))
        ]);
    }
    async startG4() {
        this.setState({ busy: true, error: '', notice: '' });
        try {
            const started = await api('/api/v1/projects/sw1/progressive/sessions', { method: 'POST' });
            const [g4Session, g4Next] = await Promise.all([
                api('/api/v1/projects/sw1/progressive/sessions/' + started.session_id),
                api('/api/v1/projects/sw1/progressive/sessions/' + started.session_id + '/next')
            ]);
            this.setState({ busy: false, g4Session, g4Next, g4Draft: '', notice: 'Research session created. Export the task packet to an engineering agent, then submit its unreviewed JSON response.' });
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    async submitG4() {
        if (!this.state.g4Session || !this.state.g4Next)
            return;
        this.setState({ busy: true, error: '', notice: '' });
        try {
            const candidate = JSON.parse(this.state.g4Draft);
            const sid = this.state.g4Session.session_id;
            const stage = this.state.g4Next.stage === 'BUFFERING' ? 'stage1' : 'stage2';
            await api('/api/v1/projects/sw1/progressive/sessions/' + sid + '/' + stage, {
                method: 'POST', body: JSON.stringify({ candidate, provenance: 'EXTERNAL_AGENT_UNVERIFIED', model_id: 'external-unspecified' })
            });
            const [g4Session, g4Next] = await Promise.all([
                api('/api/v1/projects/sw1/progressive/sessions/' + sid),
                api('/api/v1/projects/sw1/progressive/sessions/' + sid + '/next')
            ]);
            this.setState({ busy: false, g4Session, g4Next, g4Draft: '', notice: 'Unreviewed candidate recorded with source pin and dependency hash. SDS unchanged.' });
        }
        catch (e) {
            this.setState({ busy: false, error: e.message });
        }
    }
    render() {
        const s = this.state;
        const nodes = s.sds?.nodes || [];
        const filtered = nodes.filter(n => `${n.id} ${n.name} ${n.type}`.toLowerCase().includes(s.search.toLowerCase()));
        const current = nodes.find(n => n.id === s.selected);
        const related = s.proposals.filter(p => p.scope_id === s.selected);
        const connected = s.scope?.edges || [];
        return h('div', { className: 'shell' }, [
            h('header', { className: 'top', key: 'top' }, [
                h('div', { className: 'brand', key: 'brand' }, [h('span', { className: 'brand-mark', key: 'mark' }, 'S'), h('div', { key: 'brandtext' }, [
                        text('div', 'brand-title', 'SILICANA'), text('div', 'brand-sub', 'PRODUCT DEFINITION STUDIO')
                    ])]),
                h('div', { className: 'top-right', key: 'right' }, [
                    badge('INTERNAL RESEARCH ONLY'), h('span', { className: 'top-hint', key: 'hint' }, 'Local research · No approvals'),
                    h('button', { className: 'secondary small', onClick: () => this.load(), disabled: s.busy, key: 'reload' }, s.busy ? 'Refreshing…' : 'Refresh')
                ])
            ]),
            h('aside', { className: 'sidebar', key: 'sidebar' }, [
                text('div', 'section-kicker', 'PROJECT / SINGLE DIE'),
                text('div', 'project-title', s.sds ? 'SW-1 Research' : 'Loading project…'),
                text('div', 'tiny', s.sds ? `${s.sds.nodes.length} real SDS nodes · ${s.sds.edges.length} edges` : 'Awaiting source validation'),
                h('label', { className: 'search-label', key: 'search' }, [
                    text('span', 'sr-only', 'Search SDS nodes'), h('input', { value: s.search, placeholder: 'Search scopes and nodes', onChange: (e) => this.setState({ search: e.target.value }) })
                ]),
                h('nav', { className: 'node-list', 'aria-label': 'SDS node hierarchy', key: 'nav' }, filtered.map(n => h('button', { className: `node ${n.id === s.selected ? 'active' : ''}`, key: n.id, onClick: () => this.choose(n.id) }, [
                    text('span', 'node-type', n.type), text('span', 'node-name', n.name), text('span', 'node-id', n.id)
                ]))),
                text('div', 'sidebar-foot', 'Read-only canonical graph. Changes are stored as separate research proposals.')
            ]),
            h('main', { className: 'main', key: 'main' }, [
                s.error ? h('div', { role: 'alert', className: 'alert error', key: 'error' }, s.error) : null,
                s.notice ? h('div', { role: 'status', className: 'alert good', key: 'notice' }, s.notice) : null,
                s.sds ? h('div', { className: 'overview', key: 'overview' }, [
                    text('div', 'section-kicker', 'CANONICAL SDS v0.5 · EXPERIMENTAL WORKSPACE'),
                    h('div', { className: 'headline', key: 'head' }, [
                        h('div', { key: 'left' }, [text('h1', 'title', 'SW-1 / Single Die'), text('p', 'subtitle', `Schema ${s.sds.schema_version} · Revision ${s.sds.revision} · ${s.sds.maturity}`)]),
                        badge('AUTHORITY OFF')
                    ]),
                    h('div', { className: 'metrics', key: 'metrics' }, [
                        metric('Engineering digest', short(s.sds.engineering_digest, 22)), metric('SDS graph', `${s.sds.nodes.length} nodes / ${s.sds.edges.length} edges`),
                        metric('Research proposals', String(s.proposals.length)), metric('Audit events', String(s.events.length))
                    ]),
                    h('p', { className: 'disclaimer', key: 'disclaim' }, 'This workspace is not an implementation-ready contract. No founder or independent approval, SDS write-back, RTL or customer access is granted.')
                ]) :
                    text('div', 'loading', 'Loading the existing canonical SDS source…'),
                s.sds && current ? h('section', { className: 'workspace', key: 'workspace' }, [
                    h('div', { className: 'panel-heading', key: 'phead' }, [
                        h('div', { key: 'details' }, [text('div', 'section-kicker', current.type + ' · ' + current.id), text('h2', 'panel-title', current.name)]),
                        badge('Research scope')
                    ]),
                    h('div', { className: 'tabs', role: 'tablist', key: 'tabs' }, [
                        ...[['scope', 'Engineering record'], ['propose', 'Propose change'], ['history', 'Evidence history'], ['e1', 'E1 architecture candidate'], ['g4', 'Progressive E1 experiments']].map(([id, label]) => h('button', { key: id, role: 'tab', 'aria-selected': s.selectedTab === id, className: s.selectedTab === id ? 'tab on' : 'tab',
                            onClick: () => this.setState({ selectedTab: id }) }, label))
                    ]),
                    s.selectedTab === 'scope' ? h('div', { className: 'panel-body', key: 'scope' }, [
                        text('div', 'section-kicker', 'Authoritative node content (read-only)'),
                        h('pre', { className: 'data', key: 'node-json' }, JSON.stringify(current, null, 2)),
                        text('div', 'section-kicker', 'Immediate graph connections'),
                        connected.length ? h('div', { className: 'connection-list', key: 'conn' }, connected.map((e, i) => text('div', 'connection', `${e.src} — ${e.type} → ${e.dst}`, { key: i }))) : text('p', 'tiny', 'No immediate edges')
                    ]) : null,
                    s.selectedTab === 'propose' ? h('div', { className: 'panel-body', key: 'propose' }, [
                        text('p', 'explain', 'Record a research-only change to the canonical node name, or capture an unapproved scoped requirement note for future SDS qualification. Notes are not SDS amendments. No source SDS is changed.'),
                        h('form', { onSubmit: this.submit, key: 'form' }, [
                            h('label', { className: 'field', key: 'kind' }, [text('span', 'field-label', 'Research operation'),
                                h('select', { value: s.proposalKind, onChange: (e) => this.setState({ proposalKind: e.target.value, proposedValue: e.target.value === 'node.name' ? (current?.name ?? '') : '' }) }, [
                                    h('option', { value: 'node.name', key: 'name' }, 'Canonical candidate: node name'),
                                    h('option', { value: 'research.requirement_note', key: 'note' }, 'Research intake: scoped requirement note')
                                ])]),
                            h('label', { className: 'field', key: 'name' }, [text('span', 'field-label', s.proposalKind === 'node.name' ? 'Proposed node name' : 'Unapproved requirement note'),
                                s.proposalKind === 'node.name' ?
                                    h('input', { required: true, maxLength: 256, value: s.proposedValue, onChange: (e) => this.setState({ proposedValue: e.target.value }) }) :
                                    h('textarea', { required: true, maxLength: 2000, rows: 5, value: s.proposedValue, onChange: (e) => this.setState({ proposedValue: e.target.value }), placeholder: 'State the requested functional behavior, open questions, or product constraints. Not an authoritative requirement.' })]),
                            s.proposalKind === 'research.requirement_note' ? text('p', 'tiny', 'Research note only — not validated as a canonical SDS amendment, not approved, not dispatched.') : null,
                            h('label', { className: 'field', key: 'rationale' }, [text('span', 'field-label', 'Engineering rationale'), h('textarea', { required: true, maxLength: 2000, rows: 4, value: s.rationale, onChange: (e) => this.setState({ rationale: e.target.value }), placeholder: 'Describe why this candidate change is useful…' })]),
                            h('div', { className: 'pin', key: 'pin' }, `Parent pin: ${s.sds.engineering_digest}`),
                            h('button', { type: 'submit', className: 'primary', disabled: s.busy || !s.proposedValue.trim() || !s.rationale.trim(), key: 'submit' }, s.busy ? 'Validating…' : 'Validate and record proposal')
                        ])
                    ]) : null,
                    s.selectedTab === 'e1' ? h('div', { className: 'panel-body', key: 'e1' }, [
                        text('div', 'section-kicker', 'PINNED ENGINEERING EVIDENCE — NOT APPROVED'),
                        text('h3', 'panel-title', 'E1 progressive elaboration research'),
                        text('p', 'explain', 'Contractor-origin, non-generative microarchitecture candidate. No independent semantic qualification, founder acceptance, implementation authority or SDS write-back.'),
                        s.e1 ? h('div', { key: 'e1-detail' }, [
                            text('p', 'tiny', `Contract digest: ${s.e1.contract_digest}`),
                            text('p', 'tiny', `Parent research SHA-256: ${s.e1.parent_source_sha256}`),
                            text('p', 'tiny', `Qualification: ${s.e1.semantic_qualification_status} · Frozen: ${s.e1.contract_frozen} · Authority: ${s.e1.authority}`),
                            text('div', 'section-kicker', 'Candidate alternatives'),
                            ...s.e1.options.map((o) => h('div', { className: 'proposal-row', key: o.id }, [
                                h('div', { className: 'between' }, [text('strong', '', o.title || o.id), badge(o.id === s.e1.selected ? 'SELECTED CANDIDATE' : 'ALTERNATIVE')]),
                                text('p', 'tiny', `Depth ${o.depth_beats} · Minimum latency ${o.pipeline?.min_latency_empty_to_first_beat_cycles} cycles · Status ${o.status}`),
                                text('p', 'tiny', `Timing: ${o.tradeoffs?.timing || 'not documented'} · Verification: ${o.tradeoffs?.verify || 'not documented'}`)
                            ])),
                            text('div', 'section-kicker', 'Contract choice links'),
                            ...Object.entries(s.e1.choices || {}).map(([key, value]) => text('p', 'tiny', `${key}: ${value.decision} — ${value.rationale}`, { key })),
                            text('div', 'section-kicker', 'Evidence traceability (read-only)'),
                            h('pre', { className: 'data' }, JSON.stringify(s.e1Trace?.compliance_matrix ?? {}, null, 2))
                        ]) : text('p', 'tiny', 'Research evidence not available')
                    ]) : null,
                    s.selectedTab === 'g4' ? h('div', { className: 'panel-body', key: 'g4' }, [
                        text('div', 'section-kicker', 'G4 · TWO-TRANSACTION ENGINEERING EXPERIMENT'),
                        text('h3', 'panel-title', 'Progressive elaboration workspace'),
                        text('p', 'explain', 'Run bounded buffering and CSR/status proposals with pinned SDS and dependency hashes. Agents generate proposals outside this UI; this workspace records them as unreviewed research. Nothing is approved or written back.'),
                        h('button', { className: 'secondary', disabled: s.busy, onClick: this.startG4 }, 'Create new research session'),
                        s.g4Session ? h('div', { key: 'session', className: 'proposal-row' }, [
                            text('p', 'tiny', `Session ${s.g4Session.session_id}`),
                            text('p', 'tiny', `Next gate: ${s.g4Session.stage} · Independent QA: ${s.g4Session.semantic_qualification}`),
                            text('p', 'tiny', 'Founder approval: OFF · Write-back: OFF · Paid AI calls: OFF'),
                            s.g4Session.stage1 ? text('p', 'tiny', `Buffering candidate: ${s.g4Session.stage1.validated.candidate_sha256}`) : null,
                            s.g4Session.stage2 ? text('p', 'tiny', `CSR/status candidate: ${s.g4Session.stage2.validated.candidate_sha256}`) : null
                        ]) : null,
                        s.g4Next?.prompt_packet ? h('div', { key: 'prompt' }, [
                            text('div', 'section-kicker', 'NEXT PINNED AGENT TASK PACKET'),
                            h('pre', { className: 'data' }, JSON.stringify(s.g4Next.prompt_packet, null, 2)),
                            h('label', { className: 'field' }, [
                                text('span', 'field-label', 'Paste unreviewed agent JSON candidate (no founder approval)'),
                                h('textarea', { rows: 10, value: s.g4Draft, onChange: (e) => this.setState({ g4Draft: e.target.value }), placeholder: '{ "architecture": "..." }' })
                            ]),
                            h('button', { className: 'primary', disabled: s.busy || !s.g4Draft.trim(), onClick: this.submitG4 }, 'Validate provenance and record candidate')
                        ]) : s.g4Session ? text('p', 'explain', 'Both candidate submissions recorded. Independent engineering qualification and founder acceptance remain separate gates.') : null
                    ]) : null,
                    s.selectedTab === 'history' ? h('div', { className: 'panel-body', key: 'history' }, [
                        text('div', 'section-kicker', `Research proposals for ${s.selected} (${related.length})`),
                        related.length ? related.map(p => h('div', { className: 'proposal-row', key: p.id }, [
                            h('div', { className: 'between', key: 'row' }, [text('strong', '', p.record.proposed_value), badge(p.status)]),
                            text('p', 'tiny', `${p.created_at} · ${p.id}`), text('p', '', p.record.rationale),
                            text('p', 'tiny', p.record.field_path === 'research.requirement_sds_candidate' ?
                                `CANONICAL SCHEMA CHECK ONLY · Semantic review: ${p.record.semantic_qualification} · Candidate snapshot ${short(p.record.candidate_snapshot_sha256 || '', 18)} · Source note ${p.record.source_proposal_id}` :
                                p.record.candidate_engineering_digest ? `Source: ${p.record.old_value} · Candidate digest ${short(p.record.candidate_engineering_digest, 18)}` : 'Unapproved research intake · No SDS candidate digest'),
                            p.record.field_path === 'research.requirement_note' ? h('div', { key: 'candidate-action', 'data-source-note-id': p.id }, (() => {
                                const candidates = related.filter(c => c.record.field_path === 'research.requirement_sds_candidate' && c.record.source_proposal_id === p.id);
                                return candidates.length ? [
                                    text('p', 'section-kicker', `Linked SDS research candidate${candidates.length === 1 ? '' : 's'} (${candidates.length})`),
                                    ...candidates.map(c => h('div', { key: c.id, className: 'event', 'data-derived-candidate-id': c.id }, (() => {
                                        const reports = related.filter(r => r.record.field_path === 'research.requirement_qualification_report' && r.record.candidate_id === c.id);
                                        return [
                                            text('p', '', `Candidate ${c.id} · ${c.status}`),
                                            text('p', 'tiny', `Snapshot SHA-256: ${c.record.candidate_snapshot_sha256 || 'UNAVAILABLE'}`),
                                            text('p', 'tiny', `Engineering digest: ${c.record.candidate_engineering_digest || 'UNAVAILABLE'}`),
                                            text('p', 'tiny', `Validation: ${c.status === 'INVALID' ? 'INVALID — inspect validation issues' : 'CANONICAL SCHEMA CHECK ONLY'} · Semantic qualification: ${c.record.semantic_qualification || 'NOT_PERFORMED'} · Authority: ${c.record.authority || 'NONE'}`),
                                            ...reports.map(r => this.renderQualificationReport(r, related)),
                                            reports.length ? text('p', 'tiny', 'Advisory review persisted. Human clarifications are separate research evidence; no approval granted.') :
                                                s.selected === 'SUBSYS:INGRESS' && c.status === 'PROPOSED' ? h('button', { className: 'secondary small', disabled: s.busy,
                                                    onClick: () => this.prepareRequirementReview(c.id) }, 'Run advisory requirement review') :
                                                    text('p', 'tiny', 'No supported semantic review for this scope/status.')
                                        ];
                                    })())),
                                    text('p', 'tiny', 'Research candidate already prepared. Repeat submission disabled; original note is unchanged.')
                                ] : [
                                    text('p', 'tiny', 'Next step: prepare a separate schema-checked SDS candidate. This is NOT approval or semantic qualification.'),
                                    h('button', { className: 'secondary small', disabled: s.busy, onClick: () => this.prepareSdsCandidate(p.id) }, s.busy ? 'Preparing…' : 'Prepare research SDS candidate')
                                ];
                            })()) : null
                        ])) :
                            text('p', 'empty', 'No research proposals for this scope.'),
                        text('div', 'section-kicker', 'Recent project audit events'),
                        s.events.slice(-12).reverse().map(e => text('div', 'event', `${e.kind} · ${e.scope_id} · ${e.created_at}`, { key: e.id }))
                    ]) : null
                ]) : null
            ]),
            h('footer', { className: 'footer', key: 'footer' }, 'SILICANA SDS v0.5 · Internal development only · Candidate records are not approvals · Zero paid API usage')
        ]);
    }
}
function metric(label, value) { return h('div', { className: 'metric', key: label }, [text('div', 'metric-label', label), text('div', 'metric-value', value)]); }
ReactDOM.render(h(Studio), document.getElementById('root'));
