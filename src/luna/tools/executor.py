import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from luna import config
from luna.domain.actions import ActionId, ActionRequest, strip_accents
from luna.domain.matching import token_matches


def _canonical(name: str) -> str:
    """Lowercase, accent-free, punctuation-free name space used for matching."""
    return re.sub(r"[^0-9a-z]", "", strip_accents(name.lower()))


_MEDIA_TRANSPORT_VERBS = {
    ActionId.MEDIA_PAUSE: ("pause", "Pausando la reproducción."),
    ActionId.MEDIA_RESUME: ("play", "Reanudando la reproducción."),
    ActionId.MEDIA_NEXT: ("next", "Siguiente canción."),
    ActionId.MEDIA_PREV: ("previous", "Canción anterior."),
}

_PROBE_TIMEOUT_SECONDS = 3.0
_CPU_SAMPLE_INTERVAL = 0.2


@dataclass(frozen=True)
class LaunchResult:
    feedback: str
    argv: tuple[str, ...] | None = None


def _read_cpu_times() -> tuple[int, int]:
    """(idle, total) jiffies from /proc/stat's aggregate cpu line."""
    with open("/proc/stat", "r", encoding="ascii") as stat:
        fields = stat.readline().split()
    values = [int(value) for value in fields[1:] if value.isdigit()]
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return idle, sum(values)


def _cpu_percent() -> int:
    idle_before, total_before = _read_cpu_times()
    time.sleep(_CPU_SAMPLE_INTERVAL)
    idle_after, total_after = _read_cpu_times()
    idle_delta = idle_after - idle_before
    total_delta = total_after - total_before
    if total_delta <= 0:
        return 0
    return round(100 * (1 - idle_delta / total_delta))


def _mem_percent() -> int:
    with open("/proc/meminfo", "r", encoding="ascii") as meminfo:
        totals = {}
        for line in meminfo:
            key, _, rest = line.partition(":")
            totals[key] = int(rest.strip().split()[0])
            if "MemAvailable" in totals and "MemTotal" in totals:
                break
    total = totals.get("MemTotal", 0)
    available = totals.get("MemAvailable", 0)
    if total <= 0:
        return 0
    return round(100 * (total - available) / total)


class Executor:
    """Executes only whitelisted launch actions via fixed argv lists (no shell).

    Defense in depth: the action id must be known, web-app URLs come only from
    the configured whitelist, and folder/media paths are resolved home-wide
    (hidden and symlinked entries excluded) and verified to lie under an
    allowed root before launching. Transport commands go through playerctl;
    activity reporting reads /proc and never spawns anything.
    """

    def __init__(
        self,
        terminal: str = config.TERMINAL,
        browser_launch: tuple[str, ...] = config.BROWSER_LAUNCH,
        webapp_launch: tuple[str, ...] = config.WEBAPP_LAUNCH,
        file_manager_cmd: str = config.FILE_MANAGER_CMD,
        allowed_roots: tuple[Path, ...] = config.ALLOWED_FOLDER_ROOTS,
        folder_skip_hidden: bool = config.FOLDER_SKIP_HIDDEN,
        folder_index_ttl: float = config.FOLDER_INDEX_TTL_SECONDS,
        web_apps: dict[str, dict[str, str]] = config.WEB_APPS,
        home: Path | None = None,
        dry_run: bool = False,
        playerctl_cmd: tuple[str, ...] = config.PLAYERCTL_CMD,
        music_root: Path = config.MUSIC_ROOT,
        music_launch: tuple[str, ...] = config.MUSIC_LAUNCH,
        video_launch: tuple[str, ...] = config.VIDEO_LAUNCH,
        allowed_media_roots: tuple[Path, ...] = config.ALLOWED_MEDIA_ROOTS,
        media_skip_hidden: bool = config.MEDIA_SKIP_HIDDEN,
        media_index_ttl: float = config.MEDIA_INDEX_TTL_SECONDS,
        media_extensions: frozenset[str] = frozenset(config.MEDIA_EXTENSIONS),
        monitor_launch: tuple[str, ...] = config.MONITOR_LAUNCH,
    ) -> None:
        self._terminal = terminal
        self._browser_launch = browser_launch
        self._webapp_launch = webapp_launch
        self._file_manager_cmd = file_manager_cmd
        self._allowed_roots = tuple(Path(r) for r in allowed_roots)
        self._folder_skip_hidden = folder_skip_hidden
        self._folder_index_ttl = folder_index_ttl
        self._web_apps = dict(web_apps)
        self._home = home if home is not None else Path.home()
        self._dry_run = dry_run
        self._folder_index: dict[str, list[Path]] | None = None
        self._folder_index_ts = 0.0
        self._playerctl_cmd = tuple(playerctl_cmd)
        self._music_root = Path(music_root)
        self._music_launch = tuple(music_launch)
        self._video_launch = tuple(video_launch)
        self._allowed_media_roots = tuple(Path(r) for r in allowed_media_roots)
        self._media_skip_hidden = media_skip_hidden
        self._media_index_ttl = media_index_ttl
        self._media_extensions = frozenset(media_extensions)
        self._monitor_launch = tuple(monitor_launch)
        self._media_index: dict[str, list[Path]] | None = None
        self._media_index_ts = 0.0

    def perform(self, request: ActionRequest) -> LaunchResult:
        handler = {
            ActionId.OPEN_BROWSER: self._open_browser,
            ActionId.OPEN_WEBAPP: self._open_webapp,
            ActionId.OPEN_URL: self._open_url,
            ActionId.OPEN_NVIM: self._open_nvim,
            ActionId.OPEN_TERMINAL: self._open_terminal,
            ActionId.OPEN_FOLDER: self._open_folder,
            ActionId.OPEN_FILE_MANAGER: self._open_file_manager,
            ActionId.MEDIA_PAUSE: self._media_transport,
            ActionId.MEDIA_RESUME: self._media_transport,
            ActionId.MEDIA_NEXT: self._media_transport,
            ActionId.MEDIA_PREV: self._media_transport,
            ActionId.PLAY_MUSIC: self._play_music,
            ActionId.PLAY_MEDIA: self._play_media,
            ActionId.SYSTEM_ACTIVITY: self._system_activity,
            ActionId.LAUNCH_SYSTEM_MONITOR: self._launch_system_monitor,
        }.get(request.action_id)
        if handler is None:
            return LaunchResult("No puedo hacer eso, no está permitido.")
        return handler(request)

    def _launch(self, feedback: str, argv: tuple[str, ...]) -> LaunchResult:
        if not self._dry_run:
            subprocess.Popen(list(argv), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return LaunchResult(feedback=feedback, argv=argv)

    def _open_browser(self, _request: ActionRequest) -> LaunchResult:
        return self._launch("Abriendo el navegador.", self._browser_launch)

    def _open_webapp(self, request: ActionRequest) -> LaunchResult:
        name = request.params[0] if request.params else ""
        entry = self._web_apps.get(name)
        if entry is None:
            return LaunchResult(f"No sé abrir {name}.")
        url = entry["url"]
        if entry.get("mode", "webapp") == "browser":
            return self._launch(f"Abriendo {name} en el navegador.", (*self._browser_launch, url))
        return self._launch(f"Abriendo {name}.", (*self._webapp_launch, url))

    def _open_url(self, request: ActionRequest) -> LaunchResult:
        url = request.params[0] if request.params else ""
        parsed = urlparse(url)
        if parsed.scheme not in config.ALLOWED_URL_SCHEMES or not parsed.netloc:
            return LaunchResult("Esa dirección no está permitida.")
        return self._launch(f"Abriendo {parsed.netloc}.", (*self._browser_launch, url))

    def _open_nvim(self, request: ActionRequest) -> LaunchResult:
        name = request.params[0] if request.params else ""
        if name:
            path, ambiguous = self._lookup(name)
            if path is None:
                return self._not_found(name, ambiguous)
        else:
            path = self._home
        argv = (self._terminal, "--working-directory", str(path), "-e", "nvim")
        place = path.name if path != self._home else "tu carpeta principal"
        return self._launch(f"Abriendo Neovim en {place}.", argv)

    def _open_terminal(self, _request: ActionRequest) -> LaunchResult:
        return self._launch("Abriendo la terminal.", (self._terminal,))

    def _open_folder(self, request: ActionRequest) -> LaunchResult:
        name = request.params[0] if request.params else ""
        if not name:
            return self._not_found(name, False)
        path, ambiguous = self._lookup(name)
        if path is None:
            return self._not_found(name, ambiguous)
        argv = (self._terminal, "--working-directory", str(path))
        return self._launch(f"Abriendo la terminal en {path.name}.", argv)

    def _open_file_manager(self, request: ActionRequest) -> LaunchResult:
        name = request.params[0] if request.params else ""
        if name:
            resolved, ambiguous = self._lookup(name)
            if resolved is None:
                return self._not_found(name, ambiguous)
            path = resolved
        else:
            path = self._home
        argv = (self._file_manager_cmd, str(path))
        place = path.name if path != self._home else "tu carpeta principal"
        return self._launch(f"Abriendo el gestor de archivos en {place}.", argv)

    def _not_found(self, name: str, ambiguous: bool) -> LaunchResult:
        if ambiguous:
            return LaunchResult(f"Hay varias carpetas llamadas {name}.")
        return LaunchResult(f"No encontré la carpeta {name}.")

    def _lookup(self, name: str) -> tuple[Path | None, bool]:
        """Resolve a folder name to (exactly_one_path | None, ambiguous).

        Candidates are matched by exact, fuzzy (≤1 edit), or phonetic canonical
        name, guarded by a minimum requested-name length so short generic names
        do not match broadly. Homonyms are settled by depth: the shallowest
        match wins (so the real `~/Work` beats an identical name buried in
        `android-sdk/...`). When two or more homonyms share that shallowest
        depth the lookup is ambiguous; when nothing matches it is not found.
        """
        return self._lookup_in(name, self._folder_index_get(), self._allowed_roots)

    def _lookup_media(self, name: str) -> tuple[Path | None, bool]:
        return self._lookup_in(name, self._media_index_get(), self._allowed_media_roots)

    def _lookup_in(
        self,
        name: str,
        index: dict[str, list[Path]],
        roots: tuple[Path, ...],
    ) -> tuple[Path | None, bool]:
        target = _canonical(name)
        if not target:
            return None, False
        matches = self._resolution_candidates(target, index, roots)
        if not matches:
            return None, False
        depth = self._path_depth(matches[0])
        shallowest = [p for p in matches if self._path_depth(p) == depth]
        if len(shallowest) != 1:
            return None, True
        return shallowest[0], False

    def _resolution_candidates(
        self,
        target: str,
        index: dict[str, list[Path]],
        roots: tuple[Path, ...],
    ) -> list[Path]:
        """Canonical-name matches that physically live under an allowed root."""
        fuzzy_ok = len(target) >= 3
        candidates: list[Path] = []
        for canonical, paths in index.items():
            if not fuzzy_ok and canonical != target:
                continue
            if not token_matches(target, canonical, min_length=3):
                continue
            for path in paths:
                for root in roots:
                    try:
                        if path.is_relative_to(root):
                            candidates.append(path)
                            break
                    except ValueError:
                        continue
        return candidates

    @staticmethod
    def _path_depth(path: Path) -> int:
        return len(path.parts)

    def _folder_index_get(self) -> dict[str, list[Path]]:
        if self._folder_index is None or time.monotonic() - self._folder_index_ts >= self._folder_index_ttl:
            self._folder_index = self._build_folder_index()
            self._folder_index_ts = time.monotonic()
        return self._folder_index

    def _media_index_get(self) -> dict[str, list[Path]]:
        if self._media_index is None or time.monotonic() - self._media_index_ts >= self._media_index_ttl:
            self._media_index = self._build_media_index()
            self._media_index_ts = time.monotonic()
        return self._media_index

    def _build_folder_index(self) -> dict[str, list[Path]]:
        """Recursive home-wide map of canonical folder name -> matching dirs.

        Dot-prefixed directories are skipped and not descended into; symlinked
        directories are skipped so a resolved path always stays physically
        under an allowed root.
        """
        index: dict[str, list[Path]] = {}
        for root in self._allowed_roots:
            if not root.is_dir():
                continue
            for dirpath, dirnames, _files in os.walk(root, followlinks=False):
                if self._folder_skip_hidden:
                    dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                parent = Path(dirpath)
                for name in dirnames:
                    entry = parent / name
                    if entry.is_symlink():
                        continue
                    index.setdefault(_canonical(name), []).append(entry)
        return index

    def _build_media_index(self) -> dict[str, list[Path]]:
        """Map of canonical media-file stem -> matching files under media roots.

        Mirrors the folder-index guards: hidden names are skipped and never
        descended into, symlinked entries are excluded, and only configured
        media extensions are indexed. Kept separate from the folder index so
        folder commands can never resolve to a file.
        """
        index: dict[str, list[Path]] = {}
        for root in self._allowed_media_roots:
            if not root.is_dir():
                continue
            for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                if self._media_skip_hidden:
                    dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                parent = Path(dirpath)
                for name in filenames:
                    if name.startswith("."):
                        continue
                    if Path(name).suffix.lower() not in self._media_extensions:
                        continue
                    entry = parent / name
                    if entry.is_symlink():
                        continue
                    index.setdefault(_canonical(entry.stem), []).append(entry)
        return index

    def _run_probe(self, *args: str) -> subprocess.CompletedProcess[str] | None:
        try:
            return subprocess.run(
                [*self._playerctl_cmd, *args],
                capture_output=True,
                text=True,
                timeout=_PROBE_TIMEOUT_SECONDS,
            )
        except (OSError, subprocess.SubprocessError):
            return None

    def _has_players(self) -> bool | None:
        """True/False when playerctl answered, None when the probe failed."""
        probe = self._run_probe("-l")
        if probe is None:
            return None
        if probe.returncode != 0:
            return False
        return bool(probe.stdout.strip())

    def _media_transport(self, request: ActionRequest) -> LaunchResult:
        verb, feedback = _MEDIA_TRANSPORT_VERBS[request.action_id]
        players = self._has_players()
        if players is None:
            return LaunchResult("No pude controlar el reproductor.")
        if not players:
            return LaunchResult("No hay nada reproduciéndose.")
        return self._launch(feedback, (*self._playerctl_cmd, verb))

    def _play_music(self, _request: ActionRequest) -> LaunchResult:
        probe = self._run_probe("status")
        if probe is None:
            return LaunchResult("No pude comprobar el reproductor.")
        state = probe.stdout.strip().lower() if probe.returncode == 0 else ""
        if state == "playing":
            return LaunchResult("Ya hay música sonando.")
        if state == "paused":
            return self._launch("Reanudando la música.", (*self._playerctl_cmd, "play"))
        if not self._music_root.is_dir():
            return LaunchResult("No encontré tu carpeta de música.")
        feedback = "No había nada reproduciéndose. Pongo música aleatoria."
        return self._launch(feedback, (*self._music_launch, str(self._music_root)))

    def _play_media(self, request: ActionRequest) -> LaunchResult:
        name = request.params[0] if request.params else ""
        if not name:
            return self._not_found_media(name, False)
        path, ambiguous = self._lookup_media(name)
        if path is None:
            return self._not_found_media(name, ambiguous)
        return self._launch(f"Reproduciendo {path.stem}.", (*self._video_launch, str(path)))

    def _not_found_media(self, name: str, ambiguous: bool) -> LaunchResult:
        if ambiguous:
            return LaunchResult(f"Hay varios archivos llamados {name}.")
        return LaunchResult(f"No encontré {name}.")

    def _system_activity(self, _request: ActionRequest) -> LaunchResult:
        try:
            cpu = _cpu_percent()
            mem = _mem_percent()
        except OSError:
            return LaunchResult("No pude leer la actividad del sistema.")
        return LaunchResult(f"La CPU está al {cpu}% y la memoria al {mem}%.")

    def _launch_system_monitor(self, _request: ActionRequest) -> LaunchResult:
        return self._launch("Abriendo el monitor del sistema.", self._monitor_launch)