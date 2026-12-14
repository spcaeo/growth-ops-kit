"""The rule gate's core: the check registry, the page context and the result lines.

Every check is a plain function registered with @check. It gets a Ctx and calls ctx.ok(...) or ctx.fail(...).
A check that cannot read its input (no page HTML, no site checkout, no journal) must not pass: the context's
need_* helpers raise Missing, and run_check turns that into a FAIL that names the missing input and the fix.
"""
from __future__ import annotations

import datetime as dt
import inspect
import json
import os
import re
import subprocess
import sys
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import KIT_DIR, SITE_KEYS, site_setting  # noqa: E402
import records  # noqa: E402  (the one access layer for the journal, the task list and the verdicts)

PAGE_TYPES = ("money", "hub", "post", "core")
ALL = PAGE_TYPES                    # a check for every page type ("site" scope)
CHECKS: dict = {}                   # check id -> Check


class Missing(Exception):
    """An input a check needs is not there. Missing input is a FAIL, never an OK."""

    def __init__(self, what, fix):
        super().__init__(what)
        self.what, self.fix = what, fix


class Skip(Exception):
    """The check does not apply to this project (an adapter for another stack, a house feature that is switched off).
    It is printed as 'SKIP <id>: <why>' and counted apart from OK: never a fake OK.
    Skip(why, blocked=True) means the rule DOES apply but could not run (no headless browser, no way to date the page):
    printed 'BLOCKED-SKIP <id>: <why>', and `growth ready` refuses a page while any is left (audit H4)."""

    def __init__(self, why, blocked=False):
        super().__init__(why)
        self.why, self.blocked = why, blocked


class NeedsPage(Missing):
    """The check reads the rendered page. In static mode (no --url: the site pre-commit hook) it is skipped, not failed."""


@dataclass
class Check:
    cid: str
    rule: str                       # the rulebook rule the line is printed under
    types: tuple                    # page types it runs for; ("process",) for process checks
    what: str
    fn: object
    file: str
    stage: str = "build"            # build: before release; release: after the merge (gate.py page --stage release)
    needs: str = "live"             # what it reads: live (the served page), project (the project folder), nextjs (the site's code)
    where: str = ""                 # the file that defines it, relative to the kit folder (e.g. tools/gatelib/c_seo.py)
    browser: bool = False           # it opens its own headless browser: the gate may run it beside other browser checks (up to the pool)


# A measurement several checks share (they all read ctx.cache[key]): the gate takes it once, in a browser of its own, side by side
# with the other browser work, so the checks that follow find it kept. (function, the check files that read it.)
PREWARM: list = []


def prewarm(*files):
    """Mark `fn(ctx)` as the one browser measurement the checks in `files` (e.g. "c_layout.py") share. It must only fill ctx.cache."""
    def deco(fn):
        PREWARM.append((fn, tuple(files)))
        return fn
    return deco


def check(cid, rule, types=ALL, what="", stage="build", needs="live", browser=False):
    def deco(fn):
        if cid in CHECKS:
            raise ValueError(f"duplicate check id {cid}")
        src = Path(inspect.getsourcefile(fn)).resolve()
        f = src.name
        CHECKS[cid] = Check(cid, rule, tuple(types), what or (fn.__doc__ or "").strip().splitlines()[0], fn, f, stage, needs,
                            src.relative_to(KIT_DIR).as_posix(), browser)
        return fn
    return deco


@dataclass
class Line:
    level: str                      # FAIL / WARN / OK / SKIP
    rule: str
    cid: str
    what: str
    fix: str = ""
    blocked: bool = False           # a SKIP of a rule that applies but could not run (never counts as passed)

    def text(self):
        if self.level == "SKIP":
            return f"{'BLOCKED-SKIP' if self.blocked else 'SKIP'} {self.cid}: {self.what}"
        s = f"{self.level:<4} {self.rule:<5} [{self.cid}] {self.what}"
        return s + (f" -> {self.fix}" if self.fix and self.level != "OK" else "")


def run(cmd, cwd=None, timeout=300):
    """Run a command; return (exit code, stdout+stderr). Never raises."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:  # noqa: BLE001
        return 99, f"{type(e).__name__}: {e}"


# Code and data that render every page: a commit here makes every page's evidence stale (growth.json evidence.shared_paths replaces it).
SHARED_PATHS = ["src/components", "src/layouts", "src/styles", "styles", "src/lib", "src/data", "astro.config.*"]


@dataclass
class Ctx:
    """Everything a check may read. Built once per gate run; every input is optional so the
    missing-input path can be tested, and every need_* helper raises Missing when it is absent."""
    project: Path                               # the project folder (growth.json, journal/, research/, ...)
    path: str = ""                              # site path, e.g. /lawn-mowing
    url: str = ""                               # local URL of the page
    repo: Path | None = None                    # site checkout or worktree
    kit_dir: Path = field(default_factory=lambda: KIT_DIR)   # the kit's own files (tools, rules, adapters)
    ptype: str = "money"
    docs: Path | None = None                    # project docs folder (steps log, tasks.json)
    cfg: dict = field(default_factory=dict)     # growth.json
    key: str = ""                               # research file key, e.g. lawn-mowing
    today: dt.date = field(default_factory=dt.date.today)
    html: str | None = None                     # set by load_page(); None = not fetched
    status: int = 0
    lines: list = field(default_factory=list)
    cache: dict = field(default_factory=dict)
    static: bool = False                        # no page to read: only source checks run (pre-commit hook)
    skipped: list = field(default_factory=list)  # checks skipped in static mode (they need the page)
    _cur: Check | None = None

    # ---- result helpers ------------------------------------------------------------------
    def skip(self, why, blocked=False):
        self.lines.append(Line("SKIP", self._cur.rule, self._cur.cid, why, blocked=blocked))

    def stack(self):
        return (self.cfg.get("stack") or "static").lower()

    def feature(self, name):
        """The settings of a house feature switched on in growth.json "features" ({} when it is on without settings).
        Raises Skip when it is off: a rule about a part this site does not have is not applicable, not passed."""
        f = (self.cfg.get("features") or {}).get(name)
        if not f:
            raise Skip(f"feature '{name}' is off in growth.json (features.{name})")
        from .design import feature_names          # the site's own names, learned into design.json (#58), under growth.json's
        return feature_names(self, name)

    def ok(self, what):
        self.lines.append(Line("OK", self._cur.rule, self._cur.cid, what))

    def fail(self, what, fix):
        self.lines.append(Line("FAIL", self._cur.rule, self._cur.cid, what, fix))

    def warn(self, what, fix):
        self.lines.append(Line("WARN", self._cur.rule, self._cur.cid, what, fix))

    def verdict(self, problems, ok_what, fix):
        """One FAIL line listing up to 6 problems, or one OK line."""
        if problems:
            shown = "; ".join(str(p) for p in problems[:6]) + (f"; +{len(problems) - 6} more" if len(problems) > 6 else "")
            self.fail(f"{len(problems)} problem(s): {shown}", fix)
        else:
            self.ok(ok_what)

    # ---- inputs (each raises Missing when absent) ------------------------------------------
    def need_html(self):
        if not self.html:
            raise NeedsPage("page HTML (the page did not load)",
                          f"start the dev server and pass --url (got {self.url or 'no URL'}, status {self.status})")
        return self.html

    def root(self):
        if "root" not in self.cache:
            from techseo.dom import parse
            self.cache["root"] = parse(self.need_html())
        return self.cache["root"]

    def need_repo(self):
        if not self.repo or not (self.repo / ".git").exists():
            raise Missing("site checkout (--repo)", "pass --repo <site folder> or set site_repo in growth.json")
        return self.repo

    def need_path(self):
        if not self.path:
            raise Missing("page path", "pass the page path, e.g. /lawn-mowing")
        return self.path

    def need_docs(self):
        if not self.docs or not self.docs.exists():
            raise Missing("project docs folder", "create docs/ in the project folder (growth new-project makes it)")
        return self.docs

    def need_file(self, p: Path, fix):
        if not p.exists():
            raise Missing(str(p), fix)
        return p

    def need_tasks(self, fix):
        """The project's task list (a dict), read through records.py. Missing when there is none."""
        docs = self.need_docs()
        self.need_file(records.tasks_path(docs.parent, docs), fix)
        return records.tasks_doc(docs.parent)

    def git(self, *args, repo=None):
        r = repo or self.need_repo()
        code, out = run(["git", "-C", str(r), *args], timeout=60)
        if code != 0:
            raise Missing(f"git {' '.join(args)} in {r.name}", f"fix the checkout ({out.strip()[:120]})")
        return out

    def journal(self):
        """Journal entries (list of dicts) from the kit's journal/entries.jsonl."""
        if "journal" not in self.cache:
            self.need_file(records.journal_path(self.project), "growth journal add ... (no journal yet)")
            self.cache["journal"] = [json.loads(l) for l in records.journal_lines(self.project) if l.strip()]
        return self.cache["journal"]

    def page_entries(self):
        import paths
        p = paths.key(self.need_path())
        return [e for e in self.journal() if p in {paths.key(x) for x in (e.get("pages") or [])}]

    def last_commit_time(self):
        """Unix time of the page's last change in the site checkout: the newest commit that touched the page's own content
        file(s) (growth.json page_tracker.page_sources / content_globs, or evidence.content_globs) or shared code that renders
        it (growth.json evidence.shared_paths, default SHARED_PATHS). A commit that only touches OTHER pages' content does not
        count, so parallel lanes do not make every page's evidence stale. When the page's own files cannot be found, or no
        commit touches any of them, it is the newest commit of the whole checkout (the older, stricter rule)."""
        files = self.content_files()
        if files:
            shared = (self.cfg.get("evidence") or {}).get("shared_paths")
            shared = SHARED_PATHS if shared is None else [str(x) for x in shared]
            out = self.git("log", "-1", "--format=%ct", "--", *files, *shared).strip()
            if out:
                return int(out)
        return int(self.git("log", "-1", "--format=%ct").strip())

    def content_files(self):
        """Repo-relative content files of this page (page_tracker.page_sources, then page_tracker.content_globs or
        evidence.content_globs: {"glob", "address": "/{cluster}/{slug}/", "values"}); [] when the page maps to none."""
        import glob
        import paths
        want = paths.normalize(self.need_path())
        pt = self.cfg.get("page_tracker") or {}
        srcs = {paths.normalize(k): v for k, v in (pt.get("page_sources") or {}).items() if isinstance(v, (list, tuple))}
        if want in srcs and srcs[want]:
            return [str(x) for x in srcs[want]]
        out, repo = [], self.need_repo()
        for g in list(pt.get("content_globs") or []) + list((self.cfg.get("evidence") or {}).get("content_globs") or []):
            pattern, template = (g or {}).get("glob"), (g or {}).get("address")
            if not pattern or not template:
                continue
            for f in sorted(glob.glob(str(repo / pattern))):
                try:
                    text = Path(f).read_text(encoding="utf-8")
                    if f.endswith(".json"):
                        fm = json.loads(text)
                    else:
                        import yaml
                        fm = (yaml.safe_load(text.split("\n---", 1)[0][3:]) or {}) if text.startswith("---") else {}
                except (OSError, ValueError, ImportError, Exception):          # noqa: BLE001  an unreadable file maps to no page
                    continue
                if not isinstance(fm, dict):
                    continue
                fields = {k: v for k, v in fm.items() if isinstance(v, (str, int))}
                fields.setdefault("slug", Path(f).stem)
                for k, m in (g.get("values") or {}).items():
                    if fields.get(k) in m:
                        fields[k] = m[fields[k]]
                try:
                    addr = template.format(**fields)
                except (KeyError, ValueError, IndexError):
                    continue
                if paths.normalize(addr) == want:
                    out.append(os.path.relpath(f, repo))
        return out

    def fingerprint_now(self):
        """The fingerprint of the page as built now (fingerprint.py): build_dir, else the preview URL the gate reads. Cached; None
        when neither can be read. Nothing is rebuilt."""
        if "fingerprint" not in self.cache:
            import fingerprint
            try:
                self.cache["fingerprint"] = fingerprint.current(self.cfg, self.project, self.repo, self.need_path(), self.url or "")
            except Missing:
                self.cache["fingerprint"] = None
        return self.cache["fingerprint"]

    def unchanged_since(self, then) -> bool:
        """Is the page's built output the same as the fingerprint `then` stored with the evidence? False when there is none
        (old evidence: the caller keeps the commit-based rule) or the page cannot be read now."""
        import fingerprint
        mode = ((self.cfg.get("evidence") or {}).get("fresh_on") or "built")   # "page_html": shared bundles may change (2.4.8)
        return bool(then) and fingerprint.same(then, self.fingerprint_now(), mode)

    def last_change_time(self):
        """Unix time of the page's last change, so evidence (screenshots, click-through, share preview) can be checked
        for being newer. With a site checkout: its newest commit. With none (a static site): the newest file in the
        folder growth.json site_dir names, else the newest "before" capture of this page in archive/pages/. Raises Skip,
        saying what to set, when none of these exists, so a static site can still reach READY."""
        if self.repo and (self.repo / ".git").exists():
            return self.last_commit_time()
        newest = 0
        sd = self.cfg.get("site_dir")
        if sd:
            d = Path(sd).expanduser()
            d = d if d.is_absolute() else (self.project / d)
            newest = max((os.stat(f).st_mtime for f in d.rglob("*") if f.is_file() and not any(x.startswith(".") for x in f.relative_to(d).parts)), default=0)
        if not newest:
            import paths
            slug = paths.snapshot_slug(self.path)
            snaps = self.project / "archive" / "pages" / slug
            newest = max((os.stat(f).st_mtime for f in snaps.rglob("*") if f.is_file() and f.parent.name.endswith("-before")), default=0) if snaps.is_dir() else 0
        if not newest:
            raise Skip("no way to date this page's last change (no site checkout): set growth.json site_repo or site_dir, or archive the page first (growth page_archive capture <path> --stage before)", blocked=True)
        return int(newest)

    def research(self, pattern):
        """Research files that belong to the page key and match pattern (a regex). A file belongs to the key when its name
        starts with "<key>-" (never merely contains it: key "pricing" does not own "enterprise-pricing-review-...").
        The pattern is matched on the name WITHOUT the page key, so a key such as "product-review" cannot satisfy a
        "review" check by itself. A file that starts with the longer key of another pre-flighted page (key "pricing",
        other page "pricing-guide": "pricing-guide-review-<date>.md") belongs to that page. The checkpoints file
        preflight writes is never evidence of anything."""
        rdir = self.need_file(self.project / "research", "mkdir research (research files live there)")
        key = self.need_key()
        pre = key + "-"
        try:
            others = [k + "-" for k in (records.verdicts(self.project, "preflight") or {}).values()
                      for k in [k.get("key", "")] if k.startswith(pre)]
        except (OSError, ValueError, AttributeError):
            others = []
        return sorted(f for f in rdir.iterdir() if f.name.startswith(pre) and f.is_file() and not f.name.endswith("-checkpoints.md")
                      and not any(f.name.startswith(o) for o in others) and re.search(pattern, f.name[len(key):]))

    def need_key(self):
        if not self.key:
            raise Missing("page key", "pass --key, e.g. lawn-mowing")
        return self.key

    def tree_sources(self):
        """Source files of the page: its app route file plus every local import it pulls in, followed recursively."""
        if "tree" in self.cache:
            return self.cache["tree"]
        repo = self.need_repo()
        if self.stack() != "nextjs":
            return self._src_tree(repo)
        route = repo / "app" / self.need_path().strip("/") / "page.tsx"
        if self.path == "/":
            route = repo / "app" / "page.tsx"
        if not route.exists():
            raise Missing(f"route file {route.relative_to(repo)}", "check --repo and the page path")
        seen, todo = {}, [route]
        while todo:
            f = todo.pop()
            if f in seen or not f.exists():
                continue
            src = f.read_text(errors="replace")
            seen[f] = src
            for m in re.finditer(r"""(?:import|from)\s*['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]""", src):
                spec = m.group(1) or m.group(2)
                if spec.startswith("@/"):
                    base = repo / spec[2:]
                elif spec.startswith("."):
                    base = (f.parent / spec).resolve()
                else:
                    continue
                for cand in (base, *(base.with_name(base.name + ext) for ext in (".tsx", ".ts", ".css")),
                             base / "index.tsx", base / "index.ts"):
                    if cand.is_file():
                        todo.append(cand)
                        break
        self.cache["tree"] = seen
        return seen

    def _src_tree(self, repo):
        """Any non-Next stack (2.6.0): the page's route file under src/pages (its own file, else the catch-all route that
        renders it), its content file under src/content when there is one, and every local import they pull in,
        followed recursively (.astro, .ts, .tsx, .js, .mjs, .svelte, .vue; "@/" and "~/" mean src/)."""
        src = repo / "src"
        p = self.need_path().strip("/")
        cands = [src / "pages" / f"{p}.astro", src / "pages" / p / "index.astro", src / "pages" / f"{p}.md", src / "pages" / f"{p}.mdx"]
        if not p:
            cands = [src / "pages" / "index.astro"]
        starts = [c for c in cands if c.is_file()]
        if not starts:
            starts = sorted((src / "pages").rglob("[[]*.astro")) if (src / "pages").exists() else []
        slug = p.rsplit("/", 1)[-1] if p else "index"
        if (src / "content").exists():
            starts += [f for f in (src / "content").rglob(f"{slug}.*") if f.suffix in (".md", ".mdx", ".json", ".yaml", ".yml")][:3]
        if not starts:
            raise Missing(f"route file for {self.need_path()} under src/pages", "check --repo and the page path")
        seen, todo = {}, list(starts)
        exts = (".astro", ".tsx", ".ts", ".jsx", ".js", ".mjs", ".svelte", ".vue", ".css")
        text_ext = exts + (".md", ".mdx", ".json", ".yaml", ".yml")
        while todo:
            f = todo.pop()
            if f in seen or not f.is_file() or f.suffix not in text_ext:      # an imported picture is not source
                continue
            text = f.read_text(errors="replace")
            seen[f] = text
            for m in re.finditer(r"""(?:import|from)\s*['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]""", text):
                spec = m.group(1) or m.group(2)
                if spec.startswith(("@/", "~/")):
                    base = src / spec[2:]
                elif spec.startswith("."):
                    base = (f.parent / spec).resolve()
                else:
                    continue
                for cand in (base, *(base.with_name(base.name + e) for e in exts), *(base / ("index" + e) for e in exts)):
                    if cand.is_file():
                        todo.append(cand)
                        break
        self.cache["tree"] = seen
        return seen

    NEXT_GLOBS = ("app/**/*.tsx", "app/**/*.ts", "components/**/*.tsx", "components/**/*.ts", "lib/**/*.ts")
    SRC_GLOBS = ("src/**/*.astro", "src/**/*.tsx", "src/**/*.ts", "src/**/*.jsx", "src/**/*.js", "src/**/*.mjs", "src/**/*.vue",
                 "src/**/*.svelte")

    def repo_files(self, globs=None):
        """The site's source files. Default: the Next.js app/components/lib folders, or on any other stack every source
        file under src/ (Astro, Vite, SvelteKit layouts) (2.6.0). A check may pass its own globs; on a non-Next stack a
        Next-style glob (app/, components/, lib/) is read under src/ as well."""
        repo = self.need_repo()
        if globs is None:
            globs = self.NEXT_GLOBS if self.stack() == "nextjs" else self.SRC_GLOBS
        elif self.stack() != "nextjs":
            globs = tuple(globs) + tuple("src/" + g for g in globs if not g.startswith("src/"))
        out = []
        for g in globs:
            out += [p for p in repo.glob(g) if "node_modules" not in p.parts and ".next" not in p.parts]
        return sorted(set(out))

    def css_text(self):
        """The site's CSS. Next.js: the CSS files under app/ and components/. Any other stack (2.6.0): the CSS the served
        page really loads (inline <style> and linked stylesheets), else every .css file under src/ plus the <style>
        blocks of its components."""
        if "css" not in self.cache and self.stack() != "nextjs":
            parts = []
            if self.url and self.html:
                from .c_cta import page_css
                parts.append(page_css(self))
            if self.repo and not "".join(parts).strip():
                src = self.repo / "src"
                for f in sorted(src.rglob("*.css")) if src.exists() else []:
                    parts.append(f.read_text(errors="replace"))
                for f in sorted(src.rglob("*.astro")) + sorted(src.rglob("*.svelte")) + sorted(src.rglob("*.vue")) if src.exists() else []:
                    parts += re.findall(r"(?s)<style\b[^>]*>(.*?)</style>", f.read_text(errors="replace"))
            if not "".join(parts).strip():
                raise Missing("site CSS (served page or src/**/*.css)", "pass --url, or --repo with the site's source")
            self.cache["css"] = "\n".join(parts)
        if "css" not in self.cache:
            repo = self.need_repo()
            files = sorted(p for p in (repo / "app").rglob("*.css")) + sorted((repo / "components").rglob("*.css"))
            if not files:
                raise Missing("site CSS files", "check --repo")
            self.cache["css"] = "\n".join(f.read_text(errors="replace") for f in files)
        return self.cache["css"]

    def component(self, name):
        """The shared component `name` (copy, link_cards, sticky_cta, call_dialog, exit_offer, tick): growth.json
        components.<name>, else the Next.js default path, else found by file name under src/ (gatelib/components.py)."""
        from . import components
        return components.find_component(self, name)

    def test_files(self, extra=()):
        from . import components
        return components.test_files(self, extra)

    def key_path(self):
        """The page path as the link graph writes it: no trailing slash ("/" for the home page)."""
        return self.need_path().rstrip("/") or "/"

    def nx(self, key, default=None):
        """A setting of growth.json "nextjs" (how this site's code is laid out); `default` when it is not set."""
        if key in SITE_KEYS:           # stack-neutral keys: top level first, the older nextjs block as a fallback
            return site_setting(self.cfg, key, default)
        v = (self.cfg.get("nextjs") or {}).get(key)
        return default if v in (None, "", [], {}) else v

    def base_ref(self, repo=None):
        """The ref a branch is compared with (see base_ref_of); Missing, naming the setting, when there is none."""
        r = repo or self.need_repo()
        ref = base_ref_of(r, self.cfg)
        if not ref:
            raise Missing(f"the production branch (growth.json nextjs.production_branch, default main) in {r.name}",
                          "set growth.json nextjs.production_branch (and nextjs.remote) to the branch the site is published from")
        return ref

    def branch_files(self):
        """Files changed on the worktree's branch vs the production branch, plus uncommitted and untracked ones."""
        if "bfiles" not in self.cache:
            base = self.base_ref()
            code, mb = run(["git", "-C", str(self.need_repo()), "merge-base", base, "HEAD"], timeout=60)
            if code == 0 and mb.strip():
                # the working tree against where the branch left the production branch: a file the branch changed and put
                # back (an empty diff) is not listed (2.6.0)
                tracked = self.git("diff", "--name-only", mb.strip()).split()
            else:
                tracked = self.git("diff", "--name-only", base + "...HEAD").split() + self.git("diff", "--name-only", "HEAD").split()
            c = self.git("ls-files", "--others", "--exclude-standard").split()
            self.cache["bfiles"] = sorted(set(tracked + c))
        return self.cache["bfiles"]

    def commit_email(self):
        """The git identity commits must carry: growth.json commit_identity.email (older name: committer_email).
        "" when none is set: the noreply rule applies then (see identity_ok)."""
        return (self.cfg.get("commit_identity") or {}).get("email") or self.cfg.get("committer_email", "")

    def identity_ok(self, *emails):
        """True when every address is the configured commit identity; with none configured, when it is a GitHub noreply address.
        growth.json commit_identity.email_sha256 names the identity by the sha256 of the lower-case address, so a private
        repo's real address never has to be written into a project file (2.6.0)."""
        import hashlib
        h = str((self.cfg.get("commit_identity") or {}).get("email_sha256") or "").lower()
        if h:
            return all(hashlib.sha256(e.strip().lower().encode()).hexdigest() == h for e in emails)
        want = self.commit_email()
        return all((e == want) if want else e.lower().endswith("@users.noreply.github.com") for e in emails)

    def identity_rule(self):
        if (self.cfg.get("commit_identity") or {}).get("email_sha256"):
            return "by the project's commit identity (growth.json commit_identity.email_sha256)"
        want = self.commit_email()
        return f"by {want}" if want else "by a GitHub noreply address (set growth.json commit_identity.email to name another)"

    def branch_prefixes(self):
        """The branch prefixes work may happen on: growth.json branch_prefixes (default page/, article/, fix/, design/). An entry
        ending in / or - is used as written ("review-" allows review-header); any other entry gets a / ("page" means "page/")."""
        v = self.cfg.get("branch_prefixes")
        got = [str(x).strip() for x in v] if isinstance(v, list) else []
        got = [x if x.endswith(("/", "-")) else x + "/" for x in got if x]
        return got or ["page/", "article/", "fix/", "design/"]

    def site_origin(self):
        return self.cfg.get("site_url", "").rstrip("/")

    def booking_paths(self):
        """The paths a call to action may go to: the conversion path and the contact path (growth.json), without a
        trailing slash, as every caller compares them (a site whose addresses end in "/" set "/contact/" and matched none)."""
        return {p.rstrip("/") for p in (self.cfg.get("conversion_path"), (self.cfg.get("cta") or {}).get("contact_path")) if p}

    def internal_path(self, href):
        """Site path of an internal href, or None for an external/other link."""
        if not href or href.startswith(("mailto:", "tel:", "javascript:")):
            return None
        p = urllib.parse.urlsplit(urllib.parse.urljoin(self.url or self.site_origin() + "/", href))
        host = p.netloc.lower()
        local = urllib.parse.urlsplit(self.url).netloc.lower() if self.url else ""
        site = urllib.parse.urlsplit(self.site_origin()).netloc.lower()
        if host in (local, site, "www." + site):
            return p.path or "/"
        return None


def base_ref_of(repo, cfg):
    """<remote>/<production branch> (growth.json nextjs.remote, default origin; nextjs.production_branch, default main,
    else master), else the local production branch when there is no such remote. "" when none exists."""
    nx = cfg.get("nextjs") or {}
    branch, remote = nx.get("production_branch") or "", nx.get("remote") or "origin"
    for b in ([branch] if branch else ["main", "master"]):
        for cand in (f"{remote}/{b}", b):
            if run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", cand + "^{commit}"])[0] == 0:
                return cand
    return ""


def run_check(ctx: Ctx, c: Check):
    ctx._cur = c
    n = len(ctx.lines)
    if c.needs == "repo" and not ctx.repo:
        # reads the site's code on any stack (2.6.0): without the checkout it cannot run, which never counts as a pass
        ctx.skip("needs the site checkout (pass --repo, or set growth.json site_repo)", blocked=True)
        ctx._cur = None
        return
    if c.needs not in ("live", "project", "repo") and c.needs != ctx.stack():
        ctx.skip(f"no adapter for {ctx.stack()} (this check reads {c.needs} code)")
        ctx._cur = None
        return
    try:
        c.fn(ctx)
    except Skip as m:
        del ctx.lines[n:]
        ctx.skip(m.why, m.blocked)
        ctx._cur = None
        return
    except NeedsPage as m:
        if ctx.static:
            del ctx.lines[n:]
            ctx.skipped.append(c.cid)
            ctx._cur = None
            return
        ctx.fail(f"input missing: {m.what}", m.fix)
    except Missing as m:
        ctx.fail(f"input missing: {m.what}", m.fix)
    except Exception as e:  # noqa: BLE001  a crashed check is a FAIL, never a silent pass
        ctx.fail(f"check crashed: {type(e).__name__}: {str(e)[:160]}", f"fix the check ({c.file})")
    if len(ctx.lines) == n:
        ctx.fail("check printed no result", f"fix {c.file}: every check must call ok() or fail()")
    # growth.json design_exceptions: a check that does not fit this site's design, or a site-wide fault tracked as its
    # own task, prints a WARN with its reason in every run, never a silent pass; it FAILs again when the task is done or
    # its "until" date has passed (design.exception).
    # The entry must be approved by the owner (growth approve exception <id>, docs/approvals.jsonl) and never excuses an
    # evidence or process check, nor a line saying the check could not run (input missing, crashed, no result).
    fails = [ln for ln in ctx.lines[n:] if ln.level == "FAIL"]
    if fails:
        from .design import exception
        import approvals
        exc = exception(ctx, c.cid)
        if exc and exc[0] == "ok":
            for ln in fails:
                if ln.what.startswith(approvals.NEVER_EXCUSED_LINES):
                    ln.what += " (a design exception never excuses a check that could not run)"
                    continue
                ln.level = "WARN"
                ln.what = f"design exception ({exc[1]}): {ln.what}"
        elif exc:
            for ln in fails:
                ln.what += f" (design exception not used: {exc[1]})"
    # The kit's own house components (the numbered FAQ box, the ask cards, the full house-feature set) are recommendations
    # on a site that says it has its own design (growth.json house_components: false): their FAIL prints as a WARN with the
    # how-to. true = built with the kit's component library: required. Not set = not decided yet: they stay required, as
    # before, and doctor A7c asks for the answer. A line saying the check could not run stays a FAIL, and so does rule 161's
    # own line (a feature dropped with no reason in features_dropped): that is never a matter of design (#58).
    if c.cid in HOUSE_COMPONENTS:
        import approvals
        hc = ctx.cfg.get("house_components")
        for ln in ctx.lines[n:]:
            if ln.level != "FAIL" or ln.what.startswith(approvals.NEVER_EXCUSED_LINES) or ln.what.startswith("rule 161:"):
                continue
            if hc is False:
                ln.level = "WARN"
                ln.what = f"kit house component, a recommendation on this site: {ln.what}"
                ln.fix = (ln.fix + "; " if ln.fix else "") + "growth.json house_components: true makes it required"
            elif not isinstance(hc, bool):
                ln.fix = (ln.fix + "; " if ln.fix else "") + "growth.json house_components: say true (the site uses the kit's components) or false (its own design)"
    ctx._cur = None


HOUSE_COMPONENTS = frozenset({"faq.box", "faq.ask-card", "post.ask-card", "house.features"})


def short(s, n=90):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def words(s):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’$%.-]*", s or "")


def mtime(p: Path):
    return os.stat(p).st_mtime
