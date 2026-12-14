import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from 'react';
import type { KeyboardEvent, PointerEvent, ReactNode } from 'react';
import { changeSign, edit, redo, spliceExpression, undo } from './editor';
import type { Editor } from './editor';
import type { Combine, EngineStatus, Evaluate, Evaluation } from './engine';
import type { CalculationProof } from './calculation-proof';
import { enterCalculation } from './update-policy';
import { withExpressionLocale } from './calculation-proof';
import { Icon } from './icons';
import { LOCALES } from './i18n';
import type { Locale, Messages } from './i18n';
import InputNotation from './input-notation';
import { draftDecimal, editLocalizedDraft, isExactDecimal, normalizeExpression, numberPresentation } from './locale-format';
import type { LocalizedDraft } from './locale-format';
import StandardCalculationProof from './standard-calculation-proof';

type Answer = Omit<Extract<Evaluation, { ok: true }>, 'proof'>;
type Completed = { id: number; expression: string; input: string; locale: Locale; answer: Answer };
type Mode = 'exact' | 'decimal';
type MemoryAction = 'store' | 'add' | 'subtract';
type Operation = { kind: 'evaluation' | 'memory'; controller: AbortController };
type Recalled = { expression: string; revision: number };

type StandardSnapshot = {
  editor: Editor<LocalizedDraft>;
  completed: Completed | null;
  proof: CalculationProof | null;
  history: Completed[];
  memory: Answer | null;
  mode: Mode;
  editRevision: number;
  memorySource: number | null;
  recalled: Recalled | null;
  nextId: number;
  nextBinding: number;
  bindings: Map<string, Answer>;
};

export type StandardSession = { current?: StandardSnapshot };

interface StandardProps {
  locale: Locale;
  messages: Messages;
  evaluate: Evaluate;
  combine: Combine;
  engineStatus: EngineStatus;
  session: StandardSession;
  cacheEntries: number;
}

const MAX_INPUT = 4_096;
const HISTORY_LIMIT = 32;
const BINDING_LIMIT = 256;
const ZERO = { exact: '0', approximate: '0' };
const encoder = new TextEncoder();

function referenceIds(input: string): string[] {
  return Array.from(input.matchAll(/@[0-9]+/g), (match) => match[0].slice(1));
}

function errorMessage(code: string, messages: Messages) {
  switch (code) {
    case 'update_required': return messages.update.blockedHelp;
    case 'division_by_zero': return messages.divisionByZero;
    case 'domain_error': return messages.domainError;
    case 'unsupported_exponent': return messages.unsupportedOperation;
    case 'input_limit': return messages.inputLimit;
    case 'complexity_limit':
    case 'magnitude_limit':
    case 'precision_limit': return messages.processingLimit;
    case 'empty_expression':
    case 'invalid_character':
    case 'invalid_number':
    case 'unexpected_token':
    case 'missing_parenthesis':
    case 'invalid_reference':
    case 'missing_binding': return messages.invalidExpression;
    case 'invalid_bindings':
    case 'invalid_value':
    case 'engine_unavailable': return messages.engineUnavailable;
    case 'engine_timeout': return messages.engineTimeout;
    case 'engine_busy': return messages.engineBusy;
    case 'engine_cancelled': return messages.engineCancelled;
    default: return messages.unknownError;
  }
}

export default function Standard({ locale, messages: m, evaluate, combine, engineStatus, session, cacheEntries }: StandardProps) {
  const initial = session.current;
  const inputRef = useRef<HTMLInputElement>(null);
  const editRevision = useRef(initial?.editRevision ?? 0);
  const historyRevision = useRef(0);
  const memorySource = useRef(initial?.memorySource ?? null);
  const recalled = useRef(initial?.recalled ?? null);
  const operation = useRef<Operation | null>(null);
  const nextId = useRef(initial?.nextId ?? 0);
  const nextBinding = useRef(initial?.nextBinding ?? 0);
  const [retainedBindings] = useState(() => initial?.bindings ?? new Map<string, Answer>());
  const bindings = useRef(retainedBindings);
  const expressionId = useId();
  const historyId = useId();
  const referenceHelpId = useId();
  const notationId = useId();
  const [editor, setEditor] = useState<Editor<LocalizedDraft>>(() => initial?.editor ?? {
    before: [], expression: { text: '', locale }, after: [],
  });
  const expression = editor.expression.text;
  const notation = expression.trim() ? editor.expression.locale : locale;
  const [completed, setCompleted] = useState(initial?.completed ?? null);
  const [proof, setProof] = useState(initial?.proof ?? null);
  const [history, setHistory] = useState(initial?.history ?? []);
  const [memory, setMemory] = useState(initial?.memory ?? null);
  const [mode, setMode] = useState<Mode>(initial?.mode ?? 'decimal');
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState('');
  const [busy, setBusy] = useState<Operation['kind'] | null>(null);
  const numbers = useMemo(() => numberPresentation(LOCALES[locale].format), [locale]);
  const inputNumbers = useMemo(() => numberPresentation(LOCALES[notation].format), [notation]);
  const format = useMemo(() => {
    if (!cacheEntries) return numbers.format;
    const cache = new Map<string, string>();
    return (value: string) => {
      const cached = cache.get(value);
      if (cached !== undefined) return cached;
      const formatted = numbers.format(value);
      if (cache.size >= cacheEntries) {
        const oldest = cache.keys().next().value;
        if (oldest !== undefined) cache.delete(oldest);
      }
      cache.set(value, formatted);
      return formatted;
    };
  }, [numbers, cacheEntries]);

  // Typing changes the editor, not past results. Keep the list independent
  // of the current draft and resolve recalls against the live editor below.
  const historyRows = useMemo(() =>
    history.map((entry) => {
      const { expression } = entry;
      const resultId = historyId + '-' + entry.id;
      return <li className="history-item" key={entry.id}>
        <button type="button" className="history-entry"
          aria-describedby={resultId}
          aria-label={`${m.useHistory}: ${expression}`}
          data-history-id={entry.id}>
          <bdi className="history-expression">{expression}</bdi>
          <Icon name="arrow" size={15}/>
        </button>
        <bdi id={resultId} className="history-result">{format(entry.answer.exact ?? entry.answer.approximate)}</bdi>
      </li>;
    }), [history, historyId, m.useHistory, format]);

  useLayoutEffect(() => {
    session.current = {
      editor, completed, proof, history, memory, mode,
      editRevision: editRevision.current, memorySource: memorySource.current, recalled: recalled.current,
      nextId: nextId.current, nextBinding: nextBinding.current, bindings: bindings.current,
    };
  });

  useEffect(() => {
    // Editor versions and history keep their original immutable value references alive.
    if (!bindings.current.size) return;
    const expressions = [editor.expression, ...editor.before, ...editor.after].filter((entry) => entry.text.includes('@'));
    const live = new Set(expressions.flatMap((entry) => referenceIds(normalizeExpression(entry.text, draftDecimal(entry)))));
    for (const entry of history) for (const id of referenceIds(entry.input)) live.add(id);
    if (completed) for (const id of referenceIds(completed.input)) live.add(id);
    for (const id of bindings.current.keys()) if (!live.has(id)) bindings.current.delete(id);
  }, [editor, history, completed, memory]);

  useEffect(() => () => {
    const current = operation.current;
    operation.current = null;
    current?.controller.abort();
  }, []);

  const answer = completed?.answer ?? ZERO;
  const displayMode = mode === 'exact' && answer.exact === null ? 'decimal' : mode;
  const rawResult = displayMode === 'exact' ? (answer.exact ?? answer.approximate) : answer.approximate;
  const formattedResult = format(rawResult);
  const resultSize = formattedResult.length > 35 ? ' result-long' : formattedResult.length > 17 ? ' result-compact' : '';
  const alternate = displayMode === 'exact' ? answer.approximate : answer.exact;
  const decimalIsExact = isExactDecimal(answer.exact, answer.approximate);
  const acceptsWork = engineStatus === 'ready' || engineStatus === 'idle';
  const ready = acceptsWork && !busy;
  const inputAvailable = ready && Boolean(expression.trim());

  function cancelActive() {
    const current = operation.current;
    if (!current) return;
    operation.current = null;
    current.controller.abort();
    setBusy(null);
  }

  function resetResult() {
    editRevision.current++;
    recalled.current = null;
    cancelActive();
    setCompleted(null);
    setProof(null);
    setError(null);
    setFeedback('');
  }

  function updateExpression(text: string, caret?: number, source?: Locale) {
    const next = source === undefined ? editLocalizedDraft(editor.expression, text, locale) : { text, locale: source };
    if (text.length > MAX_INPUT || encoder.encode(normalizeExpression(text, draftDecimal(next))).length > MAX_INPUT) {
      setError('input_limit');
      return false;
    }
    if (text !== expression || next.locale !== editor.expression.locale) {
      resetResult();
      setEditor((previous) => edit(previous, next));
    }
    if (caret !== undefined) {
      window.requestAnimationFrame(() => inputRef.current?.setSelectionRange(caret, caret));
    }
    return true;
  }

  function editStep(direction: 'undo' | 'redo') {
    const next = direction === 'undo' ? undo(editor) : redo(editor);
    if (next === editor) return;
    resetResult();
    setEditor(next);
  }

  function expressionBindings(input: string): Record<string, string> {
    const resolved: Record<string, string> = {};
    for (const id of referenceIds(input)) {
      const stored = bindings.current.get(id);
      if (stored) resolved[id] = stored.value;
    }
    return resolved;
  }

  function applyValue(value: Answer, apply: (expression: string) => boolean) {
    if (value.exact && !/\d{257}/.test(value.exact)) return apply(value.exact);
    for (const [id, existing] of bindings.current) if (existing === value) return apply(`@${id}`);
    if (bindings.current.size >= BINDING_LIMIT) {
      setError('complexity_limit');
      return false;
    }
    const id = String(++nextBinding.current);
    bindings.current.set(id, value);
    if (apply(`@${id}`)) return true;
    bindings.current.delete(id);
    return false;
  }

  function insert(fragment: string, continues = false, wrap = false) {
    if (completed && continues) {
      applyValue(completed.answer, (value) => {
        const expression = `(${value})${fragment}`;
        return updateExpression(expression, expression.length);
      });
      return;
    }
    if (continues && recalled.current?.revision === editRevision.current &&
        recalled.current.expression === expression) {
      const continued = `(${expression})${fragment}`;
      updateExpression(continued, continued.length);
      return;
    }
    if (completed && !wrap && /^[0-9\p{Nd}.,٫(]$/u.test(fragment)) {
      updateExpression(fragment, fragment.length);
      return;
    }
    const input = inputRef.current;
    const start = input?.selectionStart ?? expression.length;
    const end = input?.selectionEnd ?? start;
    const value = wrap && start < end
      ? `${fragment}${expression.slice(start, end)})`
      : fragment;
    const update = spliceExpression(expression, start, end, value);
    return updateExpression(update.expression, update.caret);
  }

  function backspace() {
    const input = inputRef.current;
    const start = input?.selectionStart ?? expression.length;
    const end = input?.selectionEnd ?? start;
    const update = spliceExpression(expression, start === end ? Math.max(0, start - 1) : start, end, '');
    updateExpression(update.expression, update.caret);
  }

  async function run(kind: Operation['kind'], work: (signal: AbortSignal, isCurrent: () => boolean) => Promise<void>) {
    if (operation.current || !acceptsWork) return;
    const current = { kind, controller: new AbortController() };
    const release = enterCalculation(current.controller.signal, true);
    if (!release) { setError('update_required'); return; }
    const isCurrent = () => operation.current === current;
    operation.current = current;
    setBusy(kind);
    setError(null);
    setFeedback('');
    try {
      await work(current.controller.signal, isCurrent);
    } catch {
      if (isCurrent()) setError('engine_unavailable');
    } finally {
      release();
      if (isCurrent()) {
        operation.current = null;
        setBusy(null);
      }
    }
  }

  function evaluateExpression() {
    if (!expression.trim()) return;
    const input = normalizeExpression(expression, inputNumbers.decimal);
    const revision = historyRevision.current;
    void run('evaluation', async (signal, isCurrent) => {
      const result = await evaluate(input, expressionBindings(input), signal, expression);
      if (!isCurrent()) return;
      if (!result.ok) {
        setCompleted(null);
        setProof(null);
        setError(result.code);
        return;
      }
      const { proof: record, ...answer } = result;
      const current = { id: ++nextId.current, expression, input, locale: notation, answer };
      setCompleted(current);
      setProof(record ? withExpressionLocale(record, notation) : null);
      if (historyRevision.current === revision) setHistory((entries) => [current, ...entries].slice(0, HISTORY_LIMIT));
    });
  }

  function updateMemory(action: MemoryAction) {
    if (!expression.trim()) return;
    const input = normalizeExpression(expression, inputNumbers.decimal);
    void run('memory', async (signal, isCurrent) => {
      const current = completed?.input === input ? completed.answer : await evaluate(input, expressionBindings(input), signal);
      if (!isCurrent()) return;
      if (!current.ok) {
        setError(current.code);
        return;
      }

      const result = action === 'store' ? current : await combine(memory?.value ?? '', current.value, action === 'subtract', signal);
      if (!isCurrent()) return;
      if (!result.ok) {
        setError(result.code);
        return;
      }
      memorySource.current = editRevision.current;
      setMemory(result);
    });
  }

  function recallMemory() {
    if (!memory) return;
    applyValue(memory, (value) => {
      if (!expression.length || completed || memorySource.current === editRevision.current) {
        if (!updateExpression(value, value.length)) return false;
        recalled.current = { expression: value, revision: editRevision.current };
        return true;
      }
      // Parentheses preserve recalled rational values in an existing expression.
      return insert(`(${value})`) ?? false;
    });
  }

  function clearMemory() {
    if (operation.current?.kind === 'memory') cancelActive();
    memorySource.current = null;
    setMemory(null);
    setFeedback(m.memoryCleared);
  }

  async function copy() {
    if (!completed) return;
    const revision = editRevision.current;
    const plain = rawResult.replaceAll('.', numbers.decimal);
    try {
      await navigator.clipboard.writeText(plain);
      if (editRevision.current === revision) setFeedback(m.copied);
    } catch {
      if (editRevision.current === revision) setFeedback(m.copyFailed);
    }
  }

  function onExpressionKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.nativeEvent.isComposing) return;
    const key = event.key.toLowerCase();
    if ((event.ctrlKey || event.metaKey) && (key === 'z' || key === 'y')) {
      event.preventDefault();
      editStep(key === 'y' || event.shiftKey ? 'redo' : 'undo');
    } else if (key === '=' || key === 'enter') {
      event.preventDefault();
      evaluateExpression();
    } else if (key === 'escape') {
      event.preventDefault();
      updateExpression('', 0);
    }
  }

  function preserveCaret(event: PointerEvent<HTMLButtonElement>) {
    if (event.pointerType === 'mouse' && document.activeElement === inputRef.current) event.preventDefault();
  }

  function key(label: string, content: ReactNode, action: () => void, style = 'key', disabled = false) {
    return <button type="button" className={style} aria-label={label} onPointerDown={preserveCaret}
      title={label} disabled={disabled} onClick={action}>{content}</button>;
  }

  const memoryAction = (name: keyof Messages['memoryActions']) => <>
    <Icon name={name === 'clear' ? 'trash' : name} size={17}/><span>{m.memoryActions[name]}</span>
  </>;
  const digit = (value: number) => key(String(value), inputNumbers.digits[value], () => insert(inputNumbers.digits[value] ?? String(value)));
  const visibleReferences = [...new Set(referenceIds(normalizeExpression(expression, inputNumbers.decimal)))].flatMap((id) => {
    const value = bindings.current.get(id);
    return value ? [{ id, value }] : [];
  });

  return (
    <div className="workspace">
      <section className="calculator-panel" aria-labelledby="calculator-title">
        <h2 className="visually-hidden" id="calculator-title">{m.pageTitle}</h2>
        <div className="display-panel">
          <div className="display-heading">
            <div className="display-labels">
              <span className="section-label">{m.result}</span>
              {completed && displayMode === 'decimal' && !decimalIsExact && <span>{m.approximate}</span>}
            </div>
            <div className="result-modes" role="group" aria-label={m.result}>
              <button type="button" aria-pressed={displayMode === 'decimal'} onClick={() => setMode('decimal')}>{m.decimal}</button>
              <button type="button" aria-pressed={displayMode === 'exact'} disabled={answer.exact === null}
                title={answer.exact === null ? m.noExact : undefined} onClick={() => setMode('exact')}>{m.exact}</button>
            </div>
          </div>
          <output data-testid="result" data-canonical={proof?.result} className={`result-value${resultSize}`} aria-label={m.result} aria-live="polite" aria-atomic="true" dir="ltr">
            {error && !completed ? '—' : formattedResult}
          </output>
          <div className="display-secondary">
            <div className="result-detail">
              {completed && alternate && alternate !== rawResult && <>
                <span>{displayMode === 'exact' ? (decimalIsExact ? m.decimal : m.approximate) : m.exact}</span>
                <bdi>{format(alternate)}</bdi>
              </>}
            </div>
            <button type="button" className="quiet-action copy-action" aria-label={m.copy}
              title={m.copyHint} disabled={!completed} onClick={() => void copy()}>
              <Icon name="copy" size={16} />{m.copy}
            </button>
          </div>
        </div>

        <div className="expression-block">
          <div className="expression-heading">
            <label htmlFor={expressionId} className="section-label">{m.expression}</label>
            <div className="editing-actions">
              {key(m.undo, <Icon name="undo" size={17} />, () => editStep('undo'), 'icon-button', !editor.before.length)}
              {key(m.redo, <Icon name="redo" size={17} />, () => editStep('redo'), 'icon-button', !editor.after.length)}
            </div>
          </div>
          <input ref={inputRef} id={expressionId} name="expression" type="text" inputMode="text"
            className="expression-input" value={expression} placeholder={inputNumbers.digits[0] ?? '0'}
            autoComplete="off" autoCorrect="off" spellCheck={false} dir="ltr"
            aria-invalid={Boolean(error)} aria-describedby={[error && 'feedback', visibleReferences.length && referenceHelpId, notation !== locale && notationId].filter(Boolean).join(' ') || undefined}
            onChange={(event) => updateExpression(event.target.value)} onKeyDown={onExpressionKey}/>
          <InputNotation origin={notation} locale={locale} messages={m} id={notationId} />
          {visibleReferences.length > 0 && <ul id={referenceHelpId} className="value-references" aria-label={m.operations.retainedValues}>
            {visibleReferences.map(({ id, value }) => <li key={id}>
              <bdi>@{id} {value.exact === null ? '≈' : '='} {format(value.exact ?? value.approximate)}</bdi>
            </li>)}
          </ul>}
          <div id="feedback" className={`feedback${error || engineStatus === 'unavailable' ? ' feedback-error' : ''}`}
            role="status" aria-atomic="true">
            {error ? errorMessage(error, m)
              : engineStatus === 'loading' ? m.engineLoading
              : engineStatus === 'unavailable' ? m.engineUnavailable
              : busy ? m.working : feedback}
          </div>
          {busy && key(m.cancelCalculation, m.cancelCalculation, () => {
            cancelActive();
            setFeedback(m.engineCancelled);
          }, 'quiet-action')}
        </div>

        <div className="control-panel">
          <div className="memory-control" role="group" aria-label={m.memory}>
            <span className={`memory-status${memory ? ' memory-filled' : ''}`}
              title={memory ? format(memory.exact ?? memory.approximate) : m.emptyMemory}>
              <span aria-hidden="true" className="memory-initial">M</span>
              <span aria-hidden="true" className="memory-label">{m.memory}</span>
              <span className="visually-hidden">
                {memory ? `${m.memory}: ${format(memory.exact ?? memory.approximate)}` : m.emptyMemory}
              </span>
            </span>
            {key(m.clearMemory, memoryAction('clear'), clearMemory, 'memory-key', !memory && busy !== 'memory')}
            {key(m.recallMemory, memoryAction('recall'), recallMemory, 'memory-key', !memory)}
            {key(m.storeMemory, memoryAction('store'), () => updateMemory('store'), 'memory-key', !inputAvailable)}
            {key(m.addMemory, memoryAction('add'), () => updateMemory('add'), 'memory-key', !inputAvailable)}
            {key(m.subtractMemory, memoryAction('subtract'), () => updateMemory('subtract'), 'memory-key', !inputAvailable)}
          </div>
          <div className="keypad" dir="ltr">
            {key(m.openParen, '(', () => insert('('), 'key key-function')}
            {key(m.closeParen, ')', () => insert(')'), 'key key-function')}
            {key(m.squareRoot, '√', () => insert('sqrt(', false, true), 'key key-function')}
            {key(m.power, <Icon name="power" size={21}/>, () => insert('^', true), 'key key-function')}
            {key(m.clear, m.clear, () => updateExpression('', 0), 'key key-function key-clear')}
            {key(m.backspace, <Icon name="backspace" size={20} />, backspace, 'key key-function')}
            {key(m.percent, '%', () => insert('%', true), 'key key-function')}
            {key(m.divide, '÷', () => insert('/', true), 'key key-operator')}
            {digit(7)}{digit(8)}{digit(9)}
            {key(m.multiply, '×', () => insert('*', true), 'key key-operator')}
            {digit(4)}{digit(5)}{digit(6)}
            {key(m.subtract, '−', () => insert('-', true), 'key key-operator')}
            {digit(1)}{digit(2)}{digit(3)}
            {key(m.add, '+', () => insert('+', true), 'key key-operator')}
            {key(m.changeSign, '±', () => updateExpression(changeSign(expression)), 'key key-function')}
            {digit(0)}
            {key(m.decimal, inputNumbers.decimal, () => insert(inputNumbers.decimal))}
            {key(m.calculate, '=', evaluateExpression, 'key key-equals', !inputAvailable)}
          </div>
        </div>
      </section>

      <aside className="history-panel" aria-labelledby="history-title">
        <div className="history-heading">
          <Icon name="clock" size={19}/>
          <h2 id="history-title">{m.history}</h2>
          <button type="button" className="icon-button history-clear" aria-label={m.clearHistory} title={m.clearHistory}
            disabled={!history.length && busy !== 'evaluation'} onClick={() => {
              historyRevision.current++;
              setHistory([]);
              setFeedback(m.historyCleared);
            }}>
            <Icon name="trash" size={17}/>
          </button>
        </div>
        {history.length ? (
          <ol className="history-list" onClick={(event) => {
            if (!(event.target instanceof Element)) return;
            const id = event.target.closest<HTMLButtonElement>('button[data-history-id]')?.dataset.historyId;
            const entry = history.find((item) => item.id === Number(id));
            if (!entry) return;
            updateExpression(entry.expression, entry.expression.length, entry.locale);
            inputRef.current?.focus();
          }}>
            {historyRows}
          </ol>
        ) : (
          <div className="empty-history">
            <span className="empty-icon"><Icon name="clock" size={24}/></span>
            <h3>{m.emptyHistory}</h3>
            <p>{m.historyHint}</p>
          </div>
        )}
        <div className="history-note"><Icon name="lock" size={16}/><span>{m.temporary}</span></div>
      </aside>
      <StandardCalculationProof proof={proof} locale={locale} messages={m.standardRecord} />
    </div>
  );
}
