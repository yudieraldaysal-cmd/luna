import unittest

from luna.domain.actions import (
    ActionId,
    is_forbidden,
    parse_command,
    strip_accents,
)


class ParseCommandTest(unittest.TestCase):

    def test_browser(self) -> None:
        request = parse_command("abre el navegador")
        self.assertEqual(request.action_id, ActionId.OPEN_BROWSER)
        self.assertEqual(request.params, ())

    def test_browser_english_word(self) -> None:
        request = parse_command("abre el browser")
        self.assertEqual(request.action_id, ActionId.OPEN_BROWSER)

    def test_webapp_youtube(self) -> None:
        request = parse_command("abre youtube")
        self.assertEqual(request.action_id, ActionId.OPEN_WEBAPP)
        self.assertEqual(request.params, ("youtube",))

    def test_webapp_whatsapp(self) -> None:
        request = parse_command("luna abre whatsapp")
        self.assertEqual(request.action_id, ActionId.OPEN_WEBAPP)
        self.assertEqual(request.params, ("whatsapp",))

    def test_open_explicit_url(self) -> None:
        request = parse_command("abre https://example.com/docs")
        self.assertEqual(request.action_id, ActionId.OPEN_URL)
        self.assertEqual(request.params, ("https://example.com/docs",))

    def test_open_bare_domain_gets_scheme(self) -> None:
        request = parse_command("abre youtube.com")
        self.assertEqual(request.action_id, ActionId.OPEN_URL)
        self.assertEqual(request.params, ("https://youtube.com",))

    def test_unknown_bare_word_is_not_a_url(self) -> None:
        request = parse_command("abre proyecto luna")
        self.assertEqual(request.action_id, ActionId.OPEN_FOLDER)

    def test_nvim_default(self) -> None:
        request = parse_command("abre neovim")
        self.assertEqual(request.action_id, ActionId.OPEN_NVIM)
        self.assertEqual(request.params, ())

    def test_nvim_with_folder(self) -> None:
        request = parse_command("abre nvim en proyecto luna")
        self.assertEqual(request.action_id, ActionId.OPEN_NVIM)
        self.assertEqual(request.params, ("proyecto luna",))

    def test_folder(self) -> None:
        request = parse_command("abre la carpeta proyecto luna")
        self.assertEqual(request.action_id, ActionId.OPEN_FOLDER)
        self.assertEqual(request.params, ("proyecto luna",))

    def test_project(self) -> None:
        request = parse_command("abre el proyecto luna")
        self.assertEqual(request.action_id, ActionId.OPEN_FOLDER)
        self.assertEqual(request.params, ("proyecto luna",))

    def test_terminal(self) -> None:
        request = parse_command("abre la terminal")
        self.assertEqual(request.action_id, ActionId.OPEN_TERMINAL)
        self.assertEqual(request.params, ())

    def test_file_manager(self) -> None:
        request = parse_command("abre el explorador de archivos")
        self.assertEqual(request.action_id, ActionId.OPEN_FILE_MANAGER)
        self.assertEqual(request.params, ())

    def test_file_manager_with_folder(self) -> None:
        request = parse_command("abre el gestor de archivos en proyectos")
        self.assertEqual(request.action_id, ActionId.OPEN_FILE_MANAGER)
        self.assertEqual(request.params, ("proyectos",))

    def test_non_command_is_none(self) -> None:
        self.assertIsNone(parse_command("¿qué hora es?"))
        self.assertIsNone(parse_command("hola"))
        self.assertIsNone(parse_command(""))

    def test_forbidden_returns_none(self) -> None:
        self.assertIsNone(parse_command("borra mis archivos"))
        self.assertIsNone(parse_command("apaga el sistema"))


class ForbiddenTest(unittest.TestCase):

    def test_destructive_flagged(self) -> None:
        self.assertTrue(is_forbidden("luna borra mis archivos"))
        self.assertTrue(is_forbidden("elimina la carpeta"))
        self.assertTrue(is_forbidden("apaga el equipo"))
        self.assertTrue(is_forbidden("instala docker"))
        self.assertTrue(is_forbidden("sudo rm -rf /"))

    def test_benign_not_flagged(self) -> None:
        self.assertFalse(is_forbidden("abre youtube"))
        self.assertFalse(is_forbidden("abre el navegador"))
        self.assertFalse(is_forbidden("abre neovim en proyecto luna"))
        self.assertFalse(is_forbidden(""))


class PhoneticKeywordTest(unittest.TestCase):

    def test_file_manager_mis_transcribed(self) -> None:
        request = parse_command("abre el esplorador de archibos")
        self.assertEqual(request.action_id, ActionId.OPEN_FILE_MANAGER)
        self.assertEqual(request.params, ())

    def test_webapp_mis_transcribed(self) -> None:
        request = parse_command("abre yutube")
        self.assertEqual(request.action_id, ActionId.OPEN_WEBAPP)
        self.assertEqual(request.params, ("youtube",))

    def test_webapp_fuzzy_whatsapp(self) -> None:
        request = parse_command("lanza watssap")
        self.assertEqual(request.action_id, ActionId.OPEN_WEBAPP)
        self.assertEqual(request.params, ("whatsapp",))

    def test_browser_mis_transcribed(self) -> None:
        request = parse_command("abre el navagador")
        self.assertEqual(request.action_id, ActionId.OPEN_BROWSER)

    def test_nvim_mis_transcribed(self) -> None:
        request = parse_command("abre neovin en proyecto luna")
        self.assertEqual(request.action_id, ActionId.OPEN_NVIM)
        self.assertEqual(request.params, ("proyecto luna",))

    def test_opener_abreme(self) -> None:
        request = parse_command("ábreme youtube")
        self.assertEqual(request.action_id, ActionId.OPEN_WEBAPP)
        self.assertEqual(request.params, ("youtube",))

    def test_opener_abra(self) -> None:
        request = parse_command("abra la terminal")
        self.assertEqual(request.action_id, ActionId.OPEN_TERMINAL)

    def test_innocent_phrase_never_triggers(self) -> None:
        self.assertIsNone(parse_command("sobre el navegador"))
        self.assertIsNone(parse_command("libre y el navegador"))
        self.assertIsNone(parse_command("navega en youtube"))


class ExtendedActionsTest(unittest.TestCase):

    def test_transport_pause(self) -> None:
        self.assertEqual(parse_command("pausa la música").action_id, ActionId.MEDIA_PAUSE)
        self.assertEqual(parse_command("pausar el video").action_id, ActionId.MEDIA_PAUSE)

    def test_transport_resume(self) -> None:
        self.assertEqual(parse_command("reanuda la música").action_id, ActionId.MEDIA_RESUME)

    def test_transport_next(self) -> None:
        self.assertEqual(parse_command("siguiente canción").action_id, ActionId.MEDIA_NEXT)

    def test_transport_previous(self) -> None:
        self.assertEqual(parse_command("anterior canción").action_id, ActionId.MEDIA_PREV)

    def test_transport_fuzzy_stt(self) -> None:
        self.assertEqual(parse_command("pausa la musika").action_id, ActionId.MEDIA_PAUSE)

    def test_transport_no_player_phrasing_still_parses_action(self) -> None:
        self.assertIsNotNone(parse_command("siguiente"))

    def test_play_music(self) -> None:
        request = parse_command("reproduce música")
        self.assertEqual(request.action_id, ActionId.PLAY_MUSIC)
        self.assertEqual(request.params, ())

    def test_play_named_song(self) -> None:
        request = parse_command("reproduce la canción bohemian rhapsody")
        self.assertEqual(request.action_id, ActionId.PLAY_MEDIA)
        self.assertEqual(request.params, ("bohemian rhapsody",))

    def test_play_named_video(self) -> None:
        request = parse_command("reproduce el video interestelar")
        self.assertEqual(request.action_id, ActionId.PLAY_MEDIA)
        self.assertEqual(request.params, ("interestelar",))

    def test_play_video_without_name_is_none(self) -> None:
        self.assertIsNone(parse_command("reproduce el video"))

    def test_system_activity_spoken(self) -> None:
        self.assertEqual(
            parse_command("muestra actividad del sistema").action_id,
            ActionId.SYSTEM_ACTIVITY,
        )
        self.assertEqual(parse_command("dime los recursos").action_id, ActionId.SYSTEM_ACTIVITY)

    def test_launch_monitor(self) -> None:
        self.assertEqual(
            parse_command("abre el monitor del sistema").action_id,
            ActionId.LAUNCH_SYSTEM_MONITOR,
        )

    def test_forbidden_combination_with_new_verbs_refused(self) -> None:
        self.assertTrue(is_forbidden("borra la lista de reproducción"))
        self.assertIsNone(parse_command("borra la lista de reproducción"))
        self.assertIsNone(parse_command("elimina la canción de la carpeta"))

    def test_short_tokens_never_fuzzy_fire(self) -> None:
        self.assertIsNone(parse_command("pongo la mesa"))
        self.assertIsNone(parse_command("pon"))

    def test_innocent_phrases_do_not_parse(self) -> None:
        self.assertIsNone(parse_command("muestra la carpeta proyecto luna"))
        self.assertIsNone(parse_command("esto es raro"))

    def test_demonstrative_name_parses_but_resolves_nowhere(self) -> None:
        request = parse_command("pon esta película")
        self.assertEqual(request.action_id, ActionId.PLAY_MEDIA)
        self.assertEqual(request.params, ("esta",))


class StripAccentsTest(unittest.TestCase):

    def test_strip(self) -> None:
        self.assertEqual(strip_accents("proyecto-lúna ñandú áÉíÓú"), "proyecto-luna nandu aEiOu")


if __name__ == "__main__":
    unittest.main()