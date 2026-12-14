import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import type { Locale, Messages } from './i18n';
import type { RegisteredModule } from './module-registry';
import { financeModules } from './finance-modules';
import { scienceModules } from './science-modules';
import { Icon } from './icons';

interface ModuleNavigationProps {
  modules: readonly RegisteredModule[];
  selectedId: string | null;
  locale: Locale;
  messages: Messages;
  select(id: string): void;
  onShortcut(): void;
  children: ReactNode;
}

export default function ModuleNavigation({ modules, selectedId, locale, messages, select, onShortcut, children }: ModuleNavigationProps) {
  const [search, setSearch] = useState('');
  const input = useRef<HTMLInputElement>(null);
  const picker = useRef<HTMLSelectElement>(null);
  const results = useRef<HTMLDivElement>(null);
  const searchable = modules.length > 5;
  useEffect(() => {
    if (!searchable) return;
    function shortcut(event: KeyboardEvent) {
      if (event.defaultPrevented || event.isComposing || event.altKey || event.shiftKey ||
          !(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== 'k' || document.querySelector('dialog[open]')) return;
      event.preventDefault();
      onShortcut();
      input.current?.focus();
      input.current?.select();
    }
    document.addEventListener('keydown', shortcut);
    return () => document.removeEventListener('keydown', shortcut);
  }, [searchable, onShortcut]);

  // Fold Latin accents only. Combining marks carry meaning in other scripts.
  const fold = (value: string) => value.normalize('NFKD').toLocaleLowerCase(locale)
    .replace(/(\p{Script=Latin})\p{M}+/gu, '$1').replace(/[-\s]+/g, ' ');
  const query = searchable ? fold(search.trim()) : '';
  const options = modules.map((module) => ({ id: module.id, ...module.describe(messages) }));
  const matches = query ? options.filter(({ id, title, description }) =>
    [id, title, description].some(value => value && fold(value).includes(query))) : options;
  const ranked = query ? [...matches].sort((a, b) =>
    Number(fold(b.title).startsWith(query)) - Number(fold(a.title).startsWith(query))) : [];
  // Keep the native picker on the current module even if the filter excludes it.
  const choices = query ? options.filter(option => option.id === selectedId || matches.includes(option)) : options;
  const productivity = Object.keys(messages.productivity.modules);
  const groups = [
    [messages.science.labels.math_category, choices.filter(({ id }) =>
      !productivity.includes(id) && !financeModules.some((module) => module === id) && !scienceModules.some((module) => module === id))],
    [messages.science.labels.finance_category, choices.filter(({ id }) => financeModules.some((module) => module === id))],
    [messages.science.labels.science_category, choices.filter(({ id }) => scienceModules.some((module) => module === id))],
    [messages.productivity.category, choices.filter(({id}) => productivity.includes(id))],
  ] as const;

  function choose(id: string) {
    select(id);
    setSearch('');
    picker.current?.focus();
  }
  function clear() {
    setSearch('');
    input.current?.focus();
  }
  return <nav className="module-navigation" aria-label={messages.tools.navigation}
    onKeyDown={event => {
      if (event.nativeEvent.isComposing || !search) return;
      if (event.key === 'Escape') {
        event.preventDefault();
        clear();
      }
    }}>
    <div className="module-navigation-picker">
      {searchable && <div className="module-search">
        <Icon name="search" />
        <input ref={input} type="search" value={search} placeholder={messages.tools.search}
          aria-label={messages.tools.search} aria-keyshortcuts="Control+K Meta+K" maxLength={128}
          onChange={event => setSearch(event.currentTarget.value)}
          onKeyDown={event => {
            if (event.nativeEvent.isComposing || !ranked.length) return;
            if (event.key === 'Enter') {
              event.preventDefault();
              choose(ranked[0]!.id);
            } else if (event.key === 'ArrowDown') {
              event.preventDefault();
              results.current?.querySelector('button')?.focus();
            }
          }} />
        {search ? <button type="button" aria-label={messages.tools.clearSearch} title={messages.tools.clearSearch}
          onClick={clear}><Icon name="close" /></button>
          : <kbd aria-hidden="true" dir="ltr">Ctrl K</kbd>}
      </div>}
      <label className="module-picker">
        <span>{messages.operations.modulePicker}</span>
        <select ref={picker} aria-label={messages.operations.modulePicker} value={selectedId ?? ''}
          onChange={event => choose(event.currentTarget.value)}>
          {searchable ? groups.filter(([, options]) => options.length).map(([group, options]) =>
            <optgroup key={group} label={group}>
              {options.map(({ id, title }) => <option key={id} value={id}>{title}</option>)}
            </optgroup>) : matches.map(({ id, title }) => <option key={id} value={id}>{title}</option>)}
        </select>
      </label>
    </div>
    <div className="module-navigation-actions">{children}</div>
    {searchable && <div ref={results} className="module-matches">
      <span role="status" aria-atomic="true">{query && (ranked.length
        ? messages.tools.matches.replace('{count}', new Intl.NumberFormat(locale).format(ranked.length))
        : messages.tools.noMatches)}</span>
      {ranked.length > 0 && <div className="module-options">
        {ranked.map(({ id, title }, index) =>
          <button type="button" key={id} aria-current={id === selectedId || undefined}
            onClick={() => choose(id)} onKeyDown={event => {
              if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
              event.preventDefault();
              const next = index + (event.key === 'ArrowUp' ? -1 : 1);
              if (next < 0) input.current?.focus();
              else results.current?.querySelectorAll('button')[next]?.focus();
            }}>
            <bdi>{title}</bdi><Icon name="arrow" size={15}/>
          </button>)}
      </div>}
    </div>}
  </nav>;
}
