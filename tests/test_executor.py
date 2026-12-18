import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from luna.domain.actions import ActionId, ActionRequest
from luna.tools.executor import Executor


class ExecutorTest(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name) / "Projects"
        self.project = root / "Proyecto-LUNA"
        self.proyecto_z = root / "Proyecto-Z"
        self.other = root / "Otro"
        self.project.mkdir(parents=True)
        self.proyecto_z.mkdir()
        self.other.mkdir()
        self.home = Path(self._tmp.name)
        self.executor = Executor(
            terminal="alacritty",
            browser_launch=("omarchy", "launch", "browser"),
            webapp_launch=("omarchy", "launch", "webapp"),
            file_manager_cmd="xdg-open",
            allowed_roots=(root,),
            home=self.home,
            dry_run=True,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_browser(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_BROWSER))
        self.assertEqual(result.argv, ("omarchy", "launch", "browser"))
        self.assertIn("navegador", result.feedback)

    def test_webapp_opens_youtube_in_browser(self) -> None:
        # Point 8: YouTube must open as a normal tab, not as a web-app.
        result = self.executor.perform(ActionRequest(ActionId.OPEN_WEBAPP, ("youtube",)))
        self.assertEqual(result.argv, ("omarchy", "launch", "browser", "https://youtube.com/"))
        self.assertIn("youtube", result.feedback)

    def test_webapp_keeps_pwa_mode_when_configured(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_WEBAPP, ("whatsapp",)))
        self.assertEqual(
            result.argv, ("omarchy", "launch", "webapp", "https://web.whatsapp.com/")
        )

    def test_open_url_uses_browser(self) -> None:
        result = self.executor.perform(
            ActionRequest(ActionId.OPEN_URL, ("https://example.com/docs",))
        )
        self.assertEqual(result.argv, ("omarchy", "launch", "browser", "https://example.com/docs"))

    def test_open_url_rejects_non_http_scheme(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_URL, ("file:///etc/passwd",)))
        self.assertIsNone(result.argv)
        self.assertIn("no está permitida", result.feedback)

    def test_webapp_unknown_refused(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_WEBAPP, ("twitch",)))
        self.assertIsNone(result.argv)
        self.assertIn("No sé abrir", result.feedback)

    def test_nvim_in_folder(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_NVIM, ("proyecto luna",)))
        self.assertEqual(
            result.argv,
            ("alacritty", "--working-directory", str(self.project), "-e", "nvim"),
        )
        self.assertIn("Proyecto-LUNA", result.feedback)

    def test_nvim_home(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_NVIM))
        self.assertEqual(
            result.argv,
            ("alacritty", "--working-directory", str(self.home), "-e", "nvim"),
        )

    def test_folder_terminal(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("proyecto luna",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(self.project)))
        self.assertIn("Proyecto-LUNA", result.feedback)

    def test_folder_not_found_refused(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("inexistente",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré la carpeta inexistente", result.feedback)

    def test_folder_punctuation_resolves_by_name(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("../proyecto-luna",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(self.project)))
        self.assertIn("Proyecto-LUNA", result.feedback)

    def test_path_traversal_never_resolves(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("..",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré", result.feedback)

    def test_ambiguous_folder_refused(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("proyecto",)))
        self.assertIsNone(result.argv)
        self.assertIn("Hay varias carpetas llamadas proyecto", result.feedback)

    def test_terminal(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_TERMINAL))
        self.assertEqual(result.argv, ("alacritty",))
        self.assertIn("terminal", result.feedback)

    def test_file_manager_home(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FILE_MANAGER))
        self.assertEqual(result.argv, ("xdg-open", str(self.home)))
        self.assertIn("gestor de archivos", result.feedback)

    def test_file_manager_folder(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FILE_MANAGER, ("proyecto luna",)))
        self.assertEqual(result.argv, ("xdg-open", str(self.project)))

    def test_unknown_action_refused(self) -> None:
        result = self.executor.perform(ActionRequest(object()))  # type: ignore[arg-type]
        self.assertIsNone(result.argv)
        self.assertIn("no está permitido", result.feedback)

    def test_real_launch_spawns_detached(self) -> None:
        executor = Executor(allowed_roots=(self.home,), home=self.home, dry_run=False)
        with mock.patch("luna.tools.executor.subprocess.Popen") as popen:
            executor.perform(ActionRequest(ActionId.OPEN_TERMINAL))
        popen.assert_called_once()
        call = popen.call_args
        self.assertEqual(call.args[0], ["alacritty"])
        self.assertTrue(call.kwargs["start_new_session"])


class HomeWideFolderResolutionTest(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.work = self.home / "Work"
        self.tries = self.work / "tries"
        self.tries.mkdir(parents=True)
        self.project = self.home / "Projects" / "Proyecto-LUNA"
        self.project.mkdir(parents=True)
        self.hidden = self.home / ".cache" / "inner"
        self.hidden.mkdir(parents=True)
        (self.home / ".config").mkdir()
        self.executor = Executor(
            terminal="alacritty",
            file_manager_cmd="xdg-open",
            allowed_roots=(self.home,),
            home=self.home,
            dry_run=True,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_top_level_folder_opens(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("Work",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(self.work)))
        self.assertIn("Work", result.feedback)

    def test_nested_folder_resolves(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("tries",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(self.tries)))

    def test_fuzzy_phonetic_folder_resolves(self) -> None:
        music = self.home / "Music"
        music.mkdir()
        (self.home / "Projects" / "Music").mkdir(parents=True)
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("música",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(music)))

    def test_short_generic_name_only_exact(self) -> None:
        work_nested = self.home / "nested" / "wrok"
        work_nested.mkdir(parents=True)
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("wr",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré", result.feedback)

    def test_hidden_folder_excluded(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("cache",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré", result.feedback)
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("inner",)))
        self.assertIsNone(result.argv)

    def test_homonym_ambiguous_refused(self) -> None:
        (self.home / "one" / "Music").mkdir(parents=True)
        (self.home / "two" / "Music").mkdir(parents=True)
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("music",)))
        self.assertIsNone(result.argv)
        self.assertIn("Hay varias carpetas llamadas music", result.feedback)

    def test_shallowest_homonym_wins(self) -> None:
        (self.home / "android-sdk" / "tools" / "work").mkdir(parents=True)
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("work",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(self.work)))

    def test_index_refreshes_after_ttl(self) -> None:
        executor = Executor(
            terminal="alacritty",
            allowed_roots=(self.home,),
            home=self.home,
            folder_index_ttl=0.0,
            dry_run=True,
        )
        missing = executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("nuevo",)))
        self.assertIsNone(missing.argv)
        (self.work / "nuevo").mkdir()
        result = executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("nuevo",)))
        self.assertEqual(result.argv, ("alacritty", "--working-directory", str(self.work / "nuevo")))

    def test_symlinked_folder_never_resolves(self) -> None:
        outside = Path(self._tmp.name) / "fuera"
        outside.mkdir()
        (self.home / "Enlace").symlink_to(outside)
        result = self.executor.perform(ActionRequest(ActionId.OPEN_FOLDER, ("enlace",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré", result.feedback)


class MediaExecutorTestBase(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.videos = self.home / "Videos"
        self.music = self.home / "Music"
        self.videos.mkdir()
        self.music.mkdir()
        self.executor = Executor(
            allowed_roots=(self.home,),
            home=self.home,
            dry_run=True,
            playerctl_cmd=("playerctl",),
            music_root=self.music,
            music_launch=("mpv", "--shuffle", "--no-video"),
            video_launch=("mpv",),
            allowed_media_roots=(self.videos, self.music),
            monitor_launch=("alacritty", "-e", "btop"),
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    @staticmethod
    def _probe(returncode: int = 0, stdout: str = "") -> mock.Mock:
        return mock.Mock(returncode=returncode, stdout=stdout)


class MediaTransportTest(MediaExecutorTestBase):

    def test_pause_with_players(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", return_value=self._probe(stdout="mpv\n")):
            result = self.executor.perform(ActionRequest(ActionId.MEDIA_PAUSE))
        self.assertEqual(result.argv, ("playerctl", "pause"))
        self.assertIn("Pausando", result.feedback)

    def test_resume_uses_play_verb(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", return_value=self._probe(stdout="mpv\n")):
            result = self.executor.perform(ActionRequest(ActionId.MEDIA_RESUME))
        self.assertEqual(result.argv, ("playerctl", "play"))

    def test_next_and_previous(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", return_value=self._probe(stdout="mpv\n")):
            self.assertEqual(
                self.executor.perform(ActionRequest(ActionId.MEDIA_NEXT)).argv,
                ("playerctl", "next"),
            )
            self.assertEqual(
                self.executor.perform(ActionRequest(ActionId.MEDIA_PREV)).argv,
                ("playerctl", "previous"),
            )

    def test_no_player_refuses_without_launching(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", return_value=self._probe(stdout="")):
            result = self.executor.perform(ActionRequest(ActionId.MEDIA_NEXT))
        self.assertIsNone(result.argv)
        self.assertIn("No hay nada reproduciéndose", result.feedback)

    def test_probe_failure_is_honest(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", side_effect=FileNotFoundError):
            result = self.executor.perform(ActionRequest(ActionId.MEDIA_PAUSE))
        self.assertIsNone(result.argv)
        self.assertIn("No pude controlar el reproductor", result.feedback)

    def test_transport_controls_video_players_alike(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", return_value=self._probe(stdout="mpv\n")):
            result = self.executor.perform(ActionRequest(ActionId.MEDIA_PAUSE))
        self.assertEqual(result.argv, ("playerctl", "pause"))


class PlayMusicTest(MediaExecutorTestBase):

    def test_playing_reports_instead_of_relaunching(self) -> None:
        probe = self._probe(stdout="Playing")
        with mock.patch("luna.tools.executor.subprocess.run", return_value=probe):
            result = self.executor.perform(ActionRequest(ActionId.PLAY_MUSIC))
        self.assertIsNone(result.argv)
        self.assertIn("Ya hay música sonando", result.feedback)

    def test_paused_player_resumes_instead_of_relaunching(self) -> None:
        probe = self._probe(stdout="Paused")
        with mock.patch("luna.tools.executor.subprocess.run", return_value=probe):
            result = self.executor.perform(ActionRequest(ActionId.PLAY_MUSIC))
        self.assertEqual(result.argv, ("playerctl", "play"))
        self.assertIn("Reanudando", result.feedback)

    def test_nothing_playing_announces_then_shuffles_library(self) -> None:
        probe = self._probe(returncode=1, stdout="")
        with mock.patch("luna.tools.executor.subprocess.run", return_value=probe):
            result = self.executor.perform(ActionRequest(ActionId.PLAY_MUSIC))
        self.assertEqual(
            result.argv,
            ("mpv", "--shuffle", "--no-video", str(self.music)),
        )
        self.assertIn("No había nada reproduciéndose", result.feedback)
        self.assertIn("aleatoria", result.feedback)

    def test_probe_failure_never_launches(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.run", side_effect=subprocess.SubprocessError):
            result = self.executor.perform(ActionRequest(ActionId.PLAY_MUSIC))
        self.assertIsNone(result.argv)
        self.assertTrue(result.feedback)

    def test_missing_music_root_refused(self) -> None:
        self.music.rmdir()
        probe = self._probe(returncode=1, stdout="")
        with mock.patch("luna.tools.executor.subprocess.run", return_value=probe):
            result = self.executor.perform(ActionRequest(ActionId.PLAY_MUSIC))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré tu carpeta de música", result.feedback)


class PlayMediaResolutionTest(MediaExecutorTestBase):

    def setUp(self) -> None:
        super().setUp()
        self.movie = self.videos / "interestelar.mp4"
        self.movie.touch()

    def test_named_video_plays_from_videos(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("interestelar",)))
        self.assertEqual(result.argv, ("mpv", str(self.movie)))
        self.assertIn("interestelar", result.feedback.lower())

    def test_song_resolves_from_music(self) -> None:
        song = self.music / "bohemian rhapsody.flac"
        song.touch()
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("bohemian rhapsody",)))
        self.assertEqual(result.argv, ("mpv", str(song)))

    def test_unknown_name_refused(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("desconocido",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré desconocido", result.feedback)

    def test_empty_name_refused(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ()))
        self.assertIsNone(result.argv)

    def test_homonym_ambiguous_refused(self) -> None:
        (self.videos / "a").mkdir()
        (self.videos / "b").mkdir()
        (self.videos / "a" / "intro.mp3").touch()
        (self.videos / "b" / "intro.mp3").touch()
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("intro",)))
        self.assertIsNone(result.argv)
        self.assertIn("Hay varios archivos llamados intro", result.feedback)

    def test_shallowest_homonym_wins(self) -> None:
        nested = self.videos / "sub" / "intro.mp3"
        nested.parent.mkdir()
        nested.touch()
        shallow = self.videos / "intro.mp3"
        shallow.touch()
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("intro",)))
        self.assertEqual(result.argv, ("mpv", str(shallow)))

    def test_non_media_extension_ignored(self) -> None:
        (self.videos / "interestelar.txt").touch()
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("interestelar",)))
        self.assertNotEqual(result.argv, ("mpv", str(self.videos / "interestelar.txt")))
        self.assertEqual(result.argv, ("mpv", str(self.movie)))

    def test_hidden_file_excluded(self) -> None:
        (self.videos / ".secreto.mp3").touch()
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("secreto",)))
        self.assertIsNone(result.argv)

    def test_file_in_hidden_dir_excluded(self) -> None:
        hidden = self.videos / ".privado"
        hidden.mkdir()
        (hidden / "secreto.mp3").touch()
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("secreto",)))
        self.assertIsNone(result.argv)

    def test_symlinked_file_never_resolves(self) -> None:
        outside = Path(self._tmp.name) / "fuera.mp3"
        outside.touch()
        link = self.videos / "enlace.mp3"
        link.symlink_to(outside)
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("enlace",)))
        self.assertIsNone(result.argv)

    def test_traversal_attempt_refused(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("..",)))
        self.assertIsNone(result.argv)
        self.assertIn("No encontré", result.feedback)

    def test_index_refreshes_after_ttl(self) -> None:
        executor = Executor(
            allowed_roots=(self.home,),
            home=self.home,
            dry_run=True,
            allowed_media_roots=(self.videos, self.music),
            media_index_ttl=0.0,
            video_launch=("mpv",),
        )
        missing = executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("nuevo",)))
        self.assertIsNone(missing.argv)
        fresh = self.videos / "nuevo.mkv"
        fresh.touch()
        result = executor.perform(ActionRequest(ActionId.PLAY_MEDIA, ("nuevo",)))
        self.assertEqual(result.argv, ("mpv", str(fresh)))


class SystemActivityTest(MediaExecutorTestBase):

    def test_report_spoken_without_spawning(self) -> None:
        with mock.patch("luna.tools.executor.subprocess.Popen") as popen:
            result = self.executor.perform(ActionRequest(ActionId.SYSTEM_ACTIVITY))
        popen.assert_not_called()
        self.assertIsNone(result.argv)
        match = re.search(r"CPU.*?(\d+)%.*?(?:memoria|RAM).*?(\d+)%", result.feedback, re.IGNORECASE)
        self.assertIsNotNone(match)
        for value in match.groups():
            self.assertTrue(0 <= int(value) <= 100)

    def test_proc_read_failure_is_honest(self) -> None:
        with mock.patch("luna.tools.executor._cpu_percent", side_effect=OSError):
            result = self.executor.perform(ActionRequest(ActionId.SYSTEM_ACTIVITY))
        self.assertIsNone(result.argv)
        self.assertIn("No pude leer la actividad", result.feedback)

    def test_monitor_launches_btop_in_terminal(self) -> None:
        result = self.executor.perform(ActionRequest(ActionId.LAUNCH_SYSTEM_MONITOR))
        self.assertEqual(result.argv, ("alacritty", "-e", "btop"))
        self.assertIn("monitor del sistema", result.feedback)


if __name__ == "__main__":
    unittest.main()