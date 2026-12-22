import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from './api/client'

const ROUND_META = [
  { key: 'resume', title: 'Resume', range: '5–10 questions', desc: 'Projects, experience and resume details' },
  { key: 'technical', title: 'Technical', range: '10–20 questions', desc: 'Role-specific concepts and fundamentals' },
  { key: 'coding', title: 'Coding', range: '5–10 questions', desc: 'Problem solving and practical skills' },
  { key: 'hr', title: 'HR', range: '10–25 questions', desc: 'Communication and workplace situations' },
  { key: 'manager', title: 'Manager', range: '10–20 questions', desc: 'Ownership, decisions and collaboration' },
]

const IT_ROLES = [
  'python_developer',
  'django_developer',
  'backend_developer',
  'full_stack_developer',
  'software_developer',
  'java_developer',
  'data_analyst',
  'frontend_developer',
  'devops_engineer',
  'qa_engineer',
  'data_scientist',
]

const NON_IT_ROLES = [
  'hr_executive',
  'sales_executive',
  'marketing_executive',
  'customer_support',
  'business_analyst',
  'finance_executive',
  'operations_executive',
]

const ROLE_LABELS = {
  python_developer: 'Python Developer',
  django_developer: 'Django Developer',
  backend_developer: 'Backend Developer',
  full_stack_developer: 'Full Stack Developer',
  software_developer: 'Software Developer',
  java_developer: 'Java Developer',
  data_analyst: 'Data Analyst',
  frontend_developer: 'Frontend Developer',
  devops_engineer: 'DevOps Engineer',
  qa_engineer: 'QA Engineer',
  data_scientist: 'Data Scientist',
  hr_executive: 'HR Executive',
  sales_executive: 'Sales Executive',
  marketing_executive: 'Marketing Executive',
  customer_support: 'Customer Support',
  business_analyst: 'Business Analyst',
  finance_executive: 'Finance Executive',
  operations_executive: 'Operations Executive',
}

function unwrapList(value) { return Array.isArray(value) ? value : value?.results || [] }
function pretty(value = '') { return String(value).replaceAll('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase()) }
function dateLabel(value) { return value ? new Date(value).toLocaleDateString() : '—' }
function statusTone(status) { return ({ passed: 'good', completed: 'good', in_progress: 'active', available: 'active', failed: 'bad', locked: 'muted' })[status] || 'muted' }

function Icon({ name }) {
  const paths = { grid: 'M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z', file: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6 M8 13h8 M8 17h8', code: 'm8 17-5-5 5-5 M16 7l5 5-5 5 M14 4l-4 16', chart: 'M3 3v18h18 M8 16v-5 M13 16V5 M18 16v-8', mic: 'M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z M19 10v2a7 7 0 0 1-14 0v-2 M12 19v3 M8 22h8', logout: 'M10 17l5-5-5-5 M15 12H3 M12 3h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7' }
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d={paths[name] || paths.grid} /></svg>
}

function Stat({ label, value, hint }) { return <div className="stat-card"><span>{label}</span><strong>{value}</strong><small>{hint}</small></div> }
function Empty({ title, text, action }) { return <div className="empty-state"><div className="empty-mark">✦</div><h3>{title}</h3><p>{text}</p>{action}</div> }

export default function App() {
  const [section, setSection] = useState('overview')
  const [programs, setPrograms] = useState([])
  const [resumes, setResumes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [selectedProgram, setSelectedProgram] = useState(null)
  const [activeAttempt, setActiveAttempt] = useState(null)
  const [questions, setQuestions] = useState([])
  const [answers, setAnswers] = useState({})
  const [feedback, setFeedback] = useState({})
  const [report, setReport] = useState(null)
  const [busy, setBusy] = useState(false)
  const [resumeFile, setResumeFile] = useState(null)
  const [jobCategory, setJobCategory] = useState('it')
  const [roles, setRoles] = useState(['python_developer','full_stack_developer',])
  const [experience, setExperience] = useState('fresher')
  const [difficulty, setDifficulty] = useState('medium')
  const [resumeId, setResumeId] = useState('')
  const [problems, setProblems] = useState([])
  const [activeProblem, setActiveProblem] = useState(null)
  const [code, setCode] = useState('def solve():\n    # Write your solution here\n    pass\n\nif __name__ == "__main__":\n    solve()')
  const [codeResult, setCodeResult] = useState(null)
  const [history, setHistory] = useState([])

  const loadData = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const [programData, resumeData] = await Promise.all([api.programs(), api.resumes()])
      setPrograms(unwrapList(programData)); setResumes(unwrapList(resumeData))
      setResumeId((old) => old || String(unwrapList(resumeData)[0]?.id || ''))
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }, [])
  useEffect(() => { loadData() }, [loadData])

  const allAttempts = useMemo(() => programs.flatMap((p) => (p.rounds || []).map((r) => ({ ...r, program: p }))), [programs])
  const completedPrograms = programs.filter((p) => p.status === 'completed').length
  const averageScore = useMemo(() => { const scores = allAttempts.filter((a) => a.status === 'passed' && a.score != null).map((a) => Number(a.score)); return scores.length ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : 0 }, [allAttempts])

  function notify(message) { setNotice(message); window.setTimeout(() => setNotice(''), 4500) }
  async function createProgram(event) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      let chosenResume = resumeId
      if (resumeFile) { const uploaded = await api.uploadResume(resumeFile); chosenResume = String(uploaded.id); setResumeId(chosenResume); setResumeFile(null) }
      if (!chosenResume) throw new Error('Upload or select a resume before starting.')
      const created = await api.createProgram({ resume_id: Number(chosenResume), job_category: jobCategory, selected_roles: roles, experience_level: experience, difficulty, passing_score: 70 })
      await loadData(); setSelectedProgram(created); setSection('programs'); notify('Your five-round interview program is ready.')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  function toggleRole(role) { setRoles((current) => current.includes(role) ? current.filter((r) => r !== role) : [...current, role]) }

  async function openProgram(program) {
    setSelectedProgram(program); setReport(null); setActiveAttempt(null); setQuestions([]); setSection('programs')
    try {
      const latest = await api.programs(); const fresh = unwrapList(latest).find((p) => p.id === program.id) || program
      setSelectedProgram(fresh)
      const candidate = (fresh.rounds || []).find((r) => ['available', 'in_progress', 'failed'].includes(r.status))
      if (candidate?.status === 'in_progress') await openAttempt(fresh, candidate, false)
    } catch (err) { setError(err.message) }
  }
  async function openAttempt(program, attempt, start = true) {
    setBusy(true); setError('')
    try {
      const started = start ? await api.startRound(program.id, attempt.id) : null
      const questionRows = started?.questions || unwrapList(await api.roundQuestions(program.id, attempt.id))
      setSelectedProgram(program); setActiveAttempt(started || attempt); setQuestions(questionRows); setAnswers({}); setFeedback({}); setSection('programs')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function beginRound(program, attempt) {
    await openAttempt(program, attempt, true)
  }
  async function submitAnswer(question) {
    const text = (answers[question.id] || '').trim()
    if (!text) { setError('Write your answer before submitting.'); return }
    setBusy(true); setError('')
    try {
      const result = await api.answer(selectedProgram.id, activeAttempt.id, question.id, text)
      setFeedback((current) => ({ ...current, [question.id]: result })); notify('Answer submitted. Feedback is ready.')
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function finishRound() {
    setBusy(true); setError('')
    try {
      const result = await api.completeRound(selectedProgram.id, activeAttempt.id)
      notify(result.passed ? `Round passed with ${Math.round(result.score)}%.` : `Round not passed. Score: ${Math.round(result.score)}%. You can retry.`)
      setActiveAttempt(null); setQuestions([]); await loadData()
      const updated = unwrapList(await api.programs()).find((p) => p.id === selectedProgram.id)
      if (updated) setSelectedProgram(updated)
      if (result.program_completed) { const finalReport = await api.report(selectedProgram.id); setReport(finalReport) }
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function retryRound(program, attempt) {
    setBusy(true); setError('')
    try { const fresh = await api.retryRound(program.id, attempt.id); await loadData(); await openAttempt(program, fresh, true) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function loadCoding() {
    setSection('coding'); setError('')
    try { setProblems(unwrapList(await api.problems())) } catch (err) { setError(err.message) }
  }
  async function chooseProblem(problem) {
    setBusy(true)
    try { const detail = await api.problem(problem.id); setActiveProblem(detail); setCode(detail.starter_code || 'print("Hello, world!")'); setCodeResult(null) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function submitCode() {
    if (!activeProblem) return
    setBusy(true); setError('')
    try { setCodeResult(await api.submitCode(activeProblem.id, code)); } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  async function loadHistory() {
    setSection('history'); setError('')
    try { setHistory(unwrapList(await api.submissions())) } catch (err) { setError(err.message) }
  }
  function startVoice(questionId) {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) { setError('Voice input is not supported in this browser. Try Chrome or Edge.'); return }
    const recognition = new SpeechRecognition(); recognition.lang = 'en-IN'; recognition.interimResults = false
    recognition.onresult = (event) => setAnswers((current) => ({ ...current, [questionId]: `${current[questionId] || ''}${current[questionId] ? ' ' : ''}${event.results[0][0].transcript}` }))
    recognition.onerror = () => setError('Voice input could not be captured. Please try again.')
    recognition.start()
  }
  function speakQuestion(text) {
    if (!('speechSynthesis' in window)) { setError('Speech playback is not supported in this browser.'); return }
    window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
  }
  async function signOut() {
    try { await api.logout() } catch (err) { setError(err.message); return }
    window.location.href = '/accounts/login/'
  }

  async function showReport(program) {
    setBusy(true); setError('')
    try { setSelectedProgram(program); setReport(await api.report(program.id)); setSection('report') } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  const nav = [{ id: 'overview', label: 'Overview', icon: 'grid' }, { id: 'programs', label: 'My interviews', icon: 'file' }, { id: 'coding', label: 'Coding practice', icon: 'code' }, { id: 'history', label: 'Submission history', icon: 'chart' }]
  const availableRoles = jobCategory === 'it' ? IT_ROLES : NON_IT_ROLES

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#overview" onClick={() => setSection('overview')}>Interview<span>Pro</span><small>AI PRACTICE STUDIO</small></a>
      <div className="side-label">WORKSPACE</div>
      <nav>{nav.map((item) => <button key={item.id} className={`nav-item ${section === item.id ? 'selected' : ''}`} onClick={() => item.id === 'coding' ? loadCoding() : item.id === 'history' ? loadHistory() : setSection(item.id)}><Icon name={item.icon}/>{item.label}</button>)}</nav>
      <div className="sidebar-bottom"><div className="profile-avatar">IP</div><div><strong>Candidate workspace</strong><small>Interview preparation</small></div><button className="logout" type="button" onClick={signOut} title="Sign out"><Icon name="logout"/></button></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div><span className="eyebrow">YOUR CAREER, YOUR NEXT STEP</span><h1>{({ overview: 'Dashboard', programs: 'My interviews', coding: 'Coding practice', history: 'Submission history', report: 'Interview report' })[section]}</h1></div><div className="top-actions"><span className="online-dot">Workspace</span><a className="outline-button" href="/accounts/login/">Account</a></div></header>
      <div className="content-area">
        {error && <div className="alert error-alert"><span>{error}</span><button onClick={() => setError('')}>×</button></div>}
        {notice && <div className="alert success-alert">{notice}</div>}
        {loading && <div className="loading-line">Loading your workspace…</div>}

        {section === 'overview' && <>
          <section className="welcome-panel"><div><span className="pill-label">AI-POWERED INTERVIEW PREPARATION</span><h2>Turn your preparation<br/><em>into confidence.</em></h2><p>Practice five structured interview rounds, get feedback on every answer, and track your progress from one workspace.</p><button className="primary-button" onClick={() => setSection('programs')}>Start an interview <span>→</span></button></div><div className="welcome-art"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="orbit-core">IP</div><div className="orbit-tag tag-top">AI feedback</div><div className="orbit-tag tag-bottom">5 rounds</div></div></section>
          <section className="stats-grid"><Stat label="Interview programs" value={programs.length} hint="All your practice plans"/><Stat label="Completed programs" value={completedPrograms} hint="All five rounds passed"/><Stat label="Average passed score" value={`${averageScore}%`} hint="Across passed rounds"/><Stat label="Resumes uploaded" value={resumes.length} hint="Ready to use in interviews"/></section>
          <section className="section-heading"><div><span className="eyebrow">THE INTERVIEW JOURNEY</span><h2>Five rounds. One goal.</h2></div><button className="text-button" onClick={() => setSection('programs')}>View interviews →</button></section>
          <div className="round-overview">{ROUND_META.map((round, i) => <article className="round-tile" key={round.key}><div className="round-number">0{i + 1}</div><h3>{round.title}</h3><p>{round.desc}</p><small>{round.range}</small></article>)}</div>
          <section className="section-heading"><div><span className="eyebrow">RECENT ACTIVITY</span><h2>Continue where you left off</h2></div></section>
          {programs.length ? <div className="program-list">{programs.slice(0, 3).map((p) => <ProgramCard key={p.id} program={p} onOpen={openProgram} onReport={showReport}/>)}</div> : <Empty title="Your first interview starts here" text="Upload your resume and create a practice program tailored to your selected role." action={<button className="primary-button" onClick={() => setSection('programs')}>Create interview program</button>}/>}
        </>}

        {section === 'programs' && <>
          {!activeAttempt && !selectedProgram && <section className="section-heading"><div><span className="eyebrow">PERSONALIZED PRACTICE</span><h2>Create an interview program</h2><p>Choose a job category and one or more roles. Your resume is required.</p></div></section>}
          {!activeAttempt && !selectedProgram && <form className="create-card" onSubmit={createProgram}>
            <div className="form-section-title"><span>01</span><div><h3>Choose your track</h3><p>Which type of role are you preparing for?</p></div></div>
            <div className="choice-row"><button type="button" className={`choice-card ${jobCategory === 'it' ? 'active' : ''}`} onClick={() => { setJobCategory('it'); setRoles([]) }}><strong>IT / Technology</strong><small>Software, development, data and more</small></button><button type="button" className={`choice-card ${jobCategory === 'non_it' ? 'active' : ''}`} onClick={() => { setJobCategory('non_it'); setRoles([]) }}><strong>Non-IT</strong><small>Business, operations and support roles</small></button></div>
            <div className="form-section-title"><span>02</span><div><h3>Select your roles</h3><p>You can select multiple roles.</p></div></div>
            <div className="role-grid">{availableRoles.map((role) => <label className={`role-option ${roles.includes(role) ? 'checked' : ''}`} key={role}><input type="checkbox" checked={roles.includes(role)} onChange={() => toggleRole(role)}/><span>{ROLE_LABELS[role] || pretty(role)}</span></label>)}</div>
            <div className="form-section-title"><span>03</span><div><h3>Candidate profile</h3><p>Set your experience and interview difficulty.</p></div></div>
            <div className="settings-grid"><label>Experience level<select value={experience} onChange={(e) => setExperience(e.target.value)}><option value="fresher">Fresher</option><option value="0-1">0–1 year</option><option value="1-2">1–2 years</option></select></label><label>Difficulty<select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select></label></div>
            <div className="form-section-title"><span>04</span><div><h3>Attach your resume</h3><p>PDF or DOCX · Required to start your interview.</p></div></div>
            {resumes.length > 0 && <label className="field-label">Choose an uploaded resume<select value={resumeId} onChange={(e) => { setResumeId(e.target.value); setResumeFile(null) }}><option value="">Select resume</option>{resumes.map((r) => <option key={r.id} value={r.id}>{r.original_filename}</option>)}</select></label>}
            <label className="upload-box"><input type="file" accept=".pdf,.docx" onChange={(e) => setResumeFile(e.target.files?.[0] || null)}/><span className="upload-icon">↑</span><strong>{resumeFile ? resumeFile.name : 'Upload a new resume'}</strong><small>Click to browse or drop a PDF / DOCX file</small></label>
            <div className="form-footer"><span><b>70%</b> passing score · Unlimited retries · Fresh questions on retry</span><button className="primary-button" disabled={busy || !roles.length || (!resumeId && !resumeFile)}>{busy ? 'Creating…' : 'Create interview program →'}</button></div>
          </form>}
          {selectedProgram && !activeAttempt && <ProgramDetail program={selectedProgram} onBack={() => { setSelectedProgram(null); setReport(null) }} onStart={beginRound} onRetry={retryRound} onReport={showReport} busy={busy}/>}
          {activeAttempt && <section className="interview-workspace"><div className="interview-head"><button className="text-button" onClick={() => { setActiveAttempt(null); setQuestions([]); loadData() }}>← Back to rounds</button><span className="pill-label">ROUND {activeAttempt.round_number} OF 5 · {activeAttempt.round_name}</span><h2>{activeAttempt.round_name || pretty(activeAttempt.round_type)}</h2><p>Attempt #{activeAttempt.attempt_number} · Answer each question, then submit the round.</p></div><div className="question-progress"><span>{questions.filter((q) => feedback[q.id]).length} of {questions.length} answered</span><div><i style={{ width: `${questions.length ? questions.filter((q) => feedback[q.id]).length / questions.length * 100 : 0}%` }}/></div></div>
            {questions.map((q) => <article className="question-card" key={q.id}><div className="question-meta"><span>QUESTION {q.order}</span>{q.competency && <small>{q.competency}</small>}</div><h3>{q.text}</h3><div className="question-actions"><button className="mini-button" onClick={() => speakQuestion(q.text)}>▶ Listen</button><button className="mini-button" onClick={() => startVoice(q.id)}>◎ Voice answer</button></div><textarea value={answers[q.id] || ''} onChange={(e) => setAnswers((current) => ({ ...current, [q.id]: e.target.value }))} placeholder="Structure your answer clearly. Include examples where possible…" disabled={!!feedback[q.id]} rows={5}/>{feedback[q.id] ? <div className="feedback-panel"><div className="feedback-score">{Math.round(Number(feedback[q.id].score || 0) * 10)}<small>/100</small></div><div><strong>AI feedback</strong><p>{(feedback[q.id].what_was_good || []).join(' · ') || 'Your answer has been evaluated.'}</p>{feedback[q.id].improved_answer && <details><summary>View an improved answer</summary><p>{feedback[q.id].improved_answer}</p></details>}</div></div> : <button className="secondary-button" disabled={busy || !(answers[q.id] || '').trim()} onClick={() => submitAnswer(q)}>Submit answer</button>}</article>)}
            <div className="complete-round"><div><strong>Ready to finish this round?</strong><small>All questions should be answered before you complete it.</small></div><button className="primary-button" disabled={busy || !questions.length || questions.some((q) => !feedback[q.id])} onClick={finishRound}>{busy ? 'Submitting…' : 'Complete round →'}</button></div>
          </section>}
        </>}

        {section === 'coding' && <section className="coding-layout"><div className="coding-sidebar"><div className="section-heading compact"><div><span className="eyebrow">PRACTICE PROBLEMS</span><h2>Problem library</h2></div></div>{problems.length ? problems.map((p) => <button key={p.id} className={`problem-link ${activeProblem?.id === p.id ? 'active' : ''}`} onClick={() => chooseProblem(p)}><strong>{p.title}</strong><small>{pretty(p.category)} · {pretty(p.difficulty)}</small></button>) : <p className="muted-copy">No active problems found. Seed the coding problem bank from Django management commands.</p>}</div><div className="coding-main">{activeProblem ? <><span className="eyebrow">{pretty(activeProblem.category)} · {pretty(activeProblem.difficulty)}</span><h2>{activeProblem.title}</h2><p className="problem-statement">{activeProblem.statement}</p>{activeProblem.example_input && <div className="example-box"><strong>Example input</strong><code>{activeProblem.example_input}</code><strong>Expected output</strong><code>{activeProblem.example_output}</code></div>}<label className="editor-label">PYTHON 3 · SOLUTION EDITOR<textarea className="code-editor" spellCheck="false" value={code} onChange={(e) => setCode(e.target.value)} rows={18}/></label><div className="editor-footer"><span>Code runs against the problem's saved test cases.</span><button className="primary-button" disabled={busy} onClick={submitCode}>{busy ? 'Running…' : 'Run test cases →'}</button></div>{codeResult && <div className={`result-panel ${codeResult.passed ? 'result-good' : 'result-bad'}`}><strong>{codeResult.passed ? 'All test cases passed' : 'Some test cases failed'}</strong><p>{(codeResult.result?.cases || []).filter((c) => c.passed).length} / {(codeResult.result?.cases || []).length} test cases passed</p><pre>{JSON.stringify(codeResult.result || codeResult.error, null, 2)}</pre></div>}</> : <Empty title="Choose a coding problem" text="Select a problem from the library to read the prompt and write your solution."/>}</div></section>}

        {section === 'history' && <><section className="section-heading"><div><span className="eyebrow">YOUR PRACTICE LOG</span><h2>Coding submissions</h2><p>Review the results of your previous coding attempts.</p></div></section>{history.length ? <div className="table-card"><table><thead><tr><th>Problem</th><th>Language</th><th>Result</th><th>Submitted</th></tr></thead><tbody>{history.map((item) => <tr key={item.id}><td>{item.problem_title}</td><td>{pretty(item.language || 'python')}</td><td><span className={`status ${item.passed ? 'good' : 'bad'}`}>{item.passed ? 'Passed' : 'Needs work'}</span></td><td>{dateLabel(item.submitted_at)}</td></tr>)}</tbody></table></div> : <Empty title="No submissions yet" text="Solve a coding problem and your attempts will appear here." action={<button className="primary-button" onClick={loadCoding}>Explore coding practice</button>}/>}</>}

        {section === 'report' && report && <ReportView report={report} onBack={() => setSection('programs')}/>}
      </div>
    </main>
  </div>
}

function ProgramCard({ program, onOpen, onReport }) {
  const passed = (program.rounds || []).filter((r) => r.status === 'passed').length
  return <article className="program-card"><div className="program-card-main"><div className="program-icon">✦</div><div><h3>{(program.selected_roles || []).map((r) => ROLE_LABELS[r] || pretty(r)).join(', ')}</h3><p>{pretty(program.job_category)} · Created {dateLabel(program.created_at)}</p><div className="mini-progress"><i style={{ width: `${passed * 20}%` }}/></div><small>{passed}/5 rounds passed</small></div></div><div className="program-card-actions"><span className={`status ${statusTone(program.status)}`}>{pretty(program.status)}</span><button className="secondary-button" onClick={() => onOpen(program)}>Open</button>{program.status === 'completed' && <button className="text-button" onClick={() => onReport(program)}>Report</button>}</div></article>
}

function ProgramDetail({ program, onBack, onStart, onRetry, onReport, busy }) {
  const latestByRound = ROUND_META.map((meta, index) => {
    const attempts = (program.rounds || []).filter((r) => r.round_number === index + 1)
    return { meta, attempts, latest: attempts[attempts.length - 1] }
  })
  return <section className="detail-panel"><button className="text-button" onClick={onBack}>← All programs</button><div className="detail-heading"><div><span className="eyebrow">INTERVIEW PROGRAM</span><h2>{(program.selected_roles || []).map((r) => ROLE_LABELS[r] || pretty(r)).join(', ')}</h2><p>{pretty(program.job_category)} · {program.resume_name} · Passing score {program.passing_score}%</p></div><span className={`status ${statusTone(program.status)}`}>{pretty(program.status)}</span></div><div className="timeline">{latestByRound.map(({ meta, attempts, latest }, index) => <article className={`timeline-row ${latest?.status === 'passed' ? 'is-passed' : ''}`} key={meta.key}><div className="timeline-index">{latest?.status === 'passed' ? '✓' : `0${index + 1}`}</div><div className="timeline-info"><h3>{meta.title} round</h3><p>{meta.desc}</p><small>{meta.range} · {attempts.length ? `${attempts.length} attempt${attempts.length > 1 ? 's' : ''}` : 'Not started'}</small>{attempts.length > 1 && <div className="attempt-history">{attempts.map((a) => <span key={a.id}>#{a.attempt_number}: {a.score == null ? pretty(a.status) : `${Math.round(a.score)}%`}</span>)}</div>}</div><div className="timeline-action">{latest?.status === 'passed' ? <span className="status good">Passed · {Math.round(latest.score)}%</span> : latest?.status === 'failed' ? <><span className="status bad">Failed · {Math.round(latest.score)}%</span><button className="secondary-button" disabled={busy} onClick={() => onRetry(program, latest)}>Retry round</button></> : latest?.status === 'in_progress' ? <span className="status active">In progress</span> : latest?.status === 'available' ? <button className="primary-button small" disabled={busy} onClick={() => onStart(program, latest)}>Start round</button> : <span className="status muted">Locked</span>}</div></article>)}</div>{program.status === 'completed' && <button className="primary-button" onClick={() => onReport(program)}>View final report →</button>}</section>
}

function ReportView({ report, onBack }) {
  return <section className="report-page"><button className="text-button" onClick={onBack}>← Back to interview</button><div className="report-hero"><span className="eyebrow">FINAL INTERVIEW PERFORMANCE</span><h2>{report.candidate || 'Candidate'}, you completed all five rounds.</h2><div className="overall-score">{Math.round(report.overall_score)}<small>/100</small></div><p>Overall score · Passing threshold {report.passing_score}%</p></div><div className="report-rounds">{(report.rounds || []).map((round) => <article className="report-round" key={round.round_number}><div><span className="eyebrow">ROUND 0{round.round_number}</span><h3>{round.round_name}</h3><p>{round.answered_count} of {round.question_count} questions answered</p></div><strong>{Math.round(round.score)}%</strong></article>)}</div><div className="report-insights"><article><h3>Strengths</h3>{(report.rounds || []).flatMap((r) => r.strengths || []).slice(0, 12).map((s, i) => <p key={`${i}-${s}`}>✓ {s}</p>)}</article><article><h3>Improvement areas</h3>{(report.rounds || []).flatMap((r) => r.improvement_areas || []).slice(0, 12).map((s, i) => <p key={`${i}-${s}`}>↗ {s}</p>)}</article></div><button className="outline-button" onClick={() => window.print()}>Print / Save report</button></section>
}
