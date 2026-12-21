"""Static contract tests for high-risk browser workflow regressions.

These checks supplement the API tests: they protect the exact browser-side
wiring for autosave flush, step-specific recovery and context-card layout.
A real browser smoke test is still needed for pixel-level interaction.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).parents[1]
APP_JS = ROOT / "static" / "app.js"
APP_CSS = ROOT / "static" / "app.css"


class FrontendBugfixContractTests(unittest.TestCase):
    def test_autosave_flush_listens_to_input_and_change_and_exposes_flush(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("panel.addEventListener('input', schedule);", js)
        self.assertIn("panel.addEventListener('change', schedule);", js)
        self.assertIn("panel._stageAutoSaveFlush = () => saveNow(true);", js)
        self.assertIn("panel._stageAutoSaveIsDirty = isDirty;", js)
        self.assertIn("panel.removeEventListener('input', schedule);", js)
        self.assertIn("panel.removeEventListener('change', schedule);", js)

    def test_library_filters_use_structured_metadata_and_support_compact_exam_codes(self):
        js = APP_JS.read_text(encoding="utf-8")
        storage = (ROOT / "examenverwerker" / "storage.py").read_text(encoding="utf-8")
        self.assertIn("function getLibraryExamFilterFields(exam)", js)
        self.assertIn("metadata.level", js)
        self.assertIn("metadata.year", js)
        self.assertIn("metadata.period", js)
        self.assertIn("const compactCode = title.match(", js)
        self.assertIn("(havo|vwo|ha|vw)", js)
        self.assertIn("examFilters.filter(item =>", js)
        self.assertIn("item.searchableText.includes(search)", js)
        self.assertIn("control.onchange = render;", js)
        self.assertIn("draft.evidence_json AS metadata_draft_json", storage)
        self.assertIn("documents_by_exam", storage)
        self.assertIn('item["metadata"] = metadata', storage)

    def test_step3_continue_flushes_pending_selection_before_completion(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("$('#completeStitched').addEventListener('click'")
        end = js.index("    render();", start)
        completion = js[start:end]
        self.assertIn("clearTimeout(saveTimer);", completion)
        self.assertIn("await saveChain;", completion)
        self.assertIn("await persistSelections(true);", completion)
        self.assertLess(completion.index("await persistSelections(true);"),
                        completion.index("await api(`/api/exams/"))

    def test_automatic_stage_recovery_parses_step_number_and_maps_source_steps(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn(r"error.message.match(/heropen stap\s*(\d+)/i)", js)
        self.assertIn("3: {key: 'opgaven_fragments'", js)
        self.assertIn("6: {key: 'uitwerk_fragments', label: 'stap 6 · fragmenten uitwerkbijlage'}", js)
        self.assertIn("8: {key: 'cv_fragments'", js)
        self.assertIn("10: {key: 'supplement_fragments'", js)
        self.assertIn("if (!target) return;", js)
        self.assertNotIn("recoveryMap[recoveryStep] || recoveryMap[3]", js)

    def test_open_workspace_auto_skips_missing_supplement_before_answers(self):
        js = APP_JS.read_text(encoding="utf-8")
        # Ook wanneer de navigatie rechtstreeks op antwoorden uitkomt,
        # moet de browser een ontbrekende aanvulling als niet van toepassing
        # afronden, zodat stap 12 geen niet-bestaand document vereist.
        self.assertIn("next?.key === 'antwoorden' && !examHasDocumentType('aanvulling_correctievoorschrift')", js)
        self.assertIn("/api/exams/\u0024{examId}/skip-optional-supplement", js)

    def test_cv_supplement_stitched_page_has_a_tall_scrollable_viewport(self):
        js = APP_JS.read_text(encoding="utf-8")
        css = APP_CSS.read_text(encoding="utf-8")
        # De CV-aanvulling gebruikt de lange samengevoegde pagina in de
        # fragmentselectiestap. De klasse moet daar worden gezet en bij het
        # openen van een volgende stap weer worden verwijderd.
        self.assertIn("panel.classList.toggle('supplement-fragments-stage', documentType === 'aanvulling_correctievoorschrift');", js)
        self.assertIn("stagePanel?.classList.remove('supplement-fragments-stage', 'supplement-merge-stage');", js)
        self.assertIn(".stage-panel.supplement-fragments-stage .stitched-image-scroll", css)
        self.assertIn("height: clamp(360px, 70vh, 900px) !important;", css)
        self.assertIn("overflow-y: scroll !important;", css)
        self.assertIn(".stage-panel.supplement-fragments-stage .stitched-image-wrap img", css)
        self.assertIn("height: auto !important;", css)

    def test_manual_closed_answer_selection_calls_server_redetection(self):
        js = APP_JS.read_text(encoding="utf-8")
        # Een docent kan een gemiste gesloten antwoordvorm handmatig kiezen.
        # Die keuze moet de serverherkenning starten en de voorgestelde opties
        # direct in dezelfde editor tonen.
        start = js.index("if (input.value === 'gesloten' && !closedAnswerReviewState.has(number))")
        end = js.index("        refreshComplete();", start)
        block = js[start:end]
        self.assertIn("/question-analysis/closed-options", block)
        self.assertIn("closedAnswerOptionState.set(number, closedValues)", block)
        self.assertIn("renderOptionRows(card, number)", block)
        self.assertIn("notifyOptionChange()", block)

    def test_closed_answer_redetection_cannot_overwrite_manual_options(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("if (input.value === 'gesloten' && !closedAnswerReviewState.has(number))")
        end = js.index("        refreshComplete();", start)
        block = js[start:end]
        # Handmatige gesloten waarden en verouderde async-antwoorden zijn leidend.
        self.assertIn("closedAnswerReviewState.has(number)", block)
        self.assertIn("closedDetectionRequest.get(number) !== requestId", block)
        self.assertIn("?.value !== 'gesloten'", block)
        self.assertIn("closedAnswerReviewState.add(number)", js)
        self.assertIn("optionReviewState.add(number)", js)

    def test_closed_answer_redetection_failure_keeps_manual_editor_available(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("if (input.value === 'gesloten' && !closedAnswerReviewState.has(number))")
        end = js.index("        refreshComplete();", start)
        block = js[start:end]
        self.assertIn("catch (error)", block)
        self.assertIn("Herkenning niet gelukt:", block)
        self.assertIn("Voeg de alternatieven zo nodig handmatig toe.", block)

    def test_answer_review_restore_preserves_legacy_text_but_not_stale_type_or_scores(self):
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        # Historische antwoordtekst blijft intern beschikbaar, maar oude
        # vraagtypen en maximumscores mogen de actuele bronherkenning niet overschrijven.
        self.assertIn('saved_question = saved[question["question_number"]]', backend)
        self.assertIn('for key in ("answer_text", "reviewed"):', backend)
        self.assertIn('saved_value = saved_question.get(key)', backend)
        self.assertNotIn('for key in ("answer_kind", "answer_text", "cv_max_points"', backend)

    def test_automatic_answer_evidence_keeps_server_detected_scores(self):
        # De browser stuurt geen antwoordtekst of verborgen scorevelden meer.
        # De backend bewaart de actuele CV- en opgavenscore uit de serveranalyse.
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = backend.index('def complete_answers_automatically')
        end = backend.index('@app.get("/api/rubricering/taxonomy")', start)
        route = backend[start:end]
        self.assertIn("/answers/automatic-complete", js)
        self.assertNotIn("cv_max_points:detected.cv_max_points", js)
        self.assertIn('"cv_max_points": item.get("cv_max_points")', route)
        self.assertIn('"opgaven_max_points": item.get("opgaven_max_points")', route)
        self.assertIn('STORE.save_step_draft_preserving_identical_complete(', route)
        self.assertIn('complete_step(', route)

    def test_multi_exam_import_keeps_only_unprocessed_bundles_after_failure(self):
        # Elke afgeronde of bewust overgeslagen bundel verdwijnt meteen uit
        # de selectie. Een fout bij een volgende bundel mag geen reeds
        # geïmporteerde bundel opnieuw aanbieden bij een retry.
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("for (const [key, files] of groups)")
        end = js.index("if (completed.length === 1", start)
        loop = js[start:end]
        self.assertIn("const processedFiles = new Set(files);", loop)
        self.assertIn("selectedImportFiles = selectedImportFiles.filter(file => !processedFiles.has(file));", loop)
        self.assertIn("renderImportSelection();", loop)
        self.assertNotIn("selectedImportFiles = [];", loop)

    def test_sync_configuration_restores_remote_before_first_upload(self):
        project_root = Path(__file__).resolve().parents[1]
        backend = (project_root / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        frontend = (project_root / "static" / "app.js").read_text(encoding="utf-8")

        route = backend.split('@app.post("/api/sync/config")', 1)[1].split(
            '@app.post("/api/sync/run")', 1
        )[0]
        self.assertIn("restore_remote_data(DATA)", route)
        self.assertLess(route.index("restore_remote_data(DATA)"), route.index("return sync_status"))

        form = frontend.split("form.onsubmit", 1)[1].split("$('#githubSyncNow')", 1)[0]
        self.assertIn("syncStatus.restore_blocked", form)
        self.assertLess(
            form.index("syncStatus.restore_blocked"),
            form.index("api('/api/sync/run'"),
        )

    def test_step3_long_exam_image_source_and_api_route_remain_connected(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = js.index("const img = $('#stitchedImage');")
        end = js.index("const wrap = $('#stitchedImageWrap');", start)
        image_setup = js[start:end]
        self.assertIn("img.addEventListener('load'", image_setup)
        self.assertIn("img.addEventListener('error'", image_setup)
        self.assertIn("new URL(result.image_url, window.location.href)", image_setup)
        self.assertIn("img.src = imageUrl.toString();", image_setup)
        self.assertIn('"image_url": f"/api/stitched-opgaven-images/{exam_id}/exam-long.png"', backend)
        self.assertIn('@app.get("/api/stitched-opgaven-images/{exam_id}/{filename}")', backend)
        self.assertIn('"opgaven_stitched" / filename', backend)
        self.assertIn("return FileResponse(path, media_type=\"image/png\"", backend)

    def test_library_refreshes_once_when_remote_restore_finishes(self):
        js = APP_JS.read_text(encoding="utf-8")
        refresh = js.split("async function refreshGithubSyncStatus()", 1)[1].split(
            "function setupGithubSync()", 1
        )[0]
        self.assertIn("status.remote_data_status !== 'restored'", refresh)
        self.assertIn("githubLibraryRefreshAfterRestore = false", refresh)
        self.assertIn("else if (!githubLibraryRefreshAfterRestore)", refresh)
        self.assertIn("if (libraryView && !libraryView.hidden) await loadLibrary();", refresh)
        self.assertIn("let githubLibraryRefreshAfterRestore = false;", js)

    def test_erratum_stage_follows_context_and_question_selection_and_persists_exclusions(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        domain = (ROOT / "examenverwerker" / "domain.py").read_text(encoding="utf-8")
        self.assertIn("next?.key === 'erratum' && !examHasDocumentType('erratum')", js)
        self.assertIn("else if (activeStep?.key === 'erratum') renderErratumStage();", js)
        self.assertIn("/api/exams/${state.examId}/erratum-analysis", js)
        self.assertIn("excluded_question_numbers:excluded", js)
        self.assertIn('WorkflowStep("erratum"', domain)
        self.assertLess(domain.index('WorkflowStep("opgaven_fragments"'), domain.index('WorkflowStep("erratum"'))
        self.assertLess(domain.index('WorkflowStep("erratum"'), domain.index('WorkflowStep("opgaven_analyse"'))
        self.assertIn('("snippets", "erratum")', domain)
        self.assertIn('@app.get("/api/exams/{exam_id}/erratum-analysis")', backend)
        self.assertIn('if step_key == "erratum":', backend)

    def test_exercise_dataset_builder_excludes_confirmed_erratum_questions(self):
        builder = (ROOT.parents[1] / "scripts" / "build-examenoefenen-data.mjs").read_text(encoding="utf-8")
        helper = (ROOT.parents[1] / "scripts" / "exam-erratum-utils.mjs").read_text(encoding="utf-8")
        self.assertIn("getExcludedQuestionNumbers(exam)", builder)
        self.assertIn("filterQuestionRecords(", builder)
        self.assertIn("exam?.steps?.erratum?.evidence?.excluded_question_numbers", helper)
        self.assertIn("filterQuestionNumbers", helper)

    def test_launcher_avoids_an_already_running_old_server_and_marks_version(self):
        root = Path(__file__).parents[1]
        batch = (root / "start.bat").read_text(encoding="utf-8")
        powershell = (root / "start.ps1").read_text(encoding="utf-8")
        html = (root / "templates" / "index.html").read_text(encoding="utf-8")
        backend = (root / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        self.assertIn("APP_PORT", batch)
        self.assertIn("TcpListener", batch)
        test_launcher = (root / "start-test.bat").read_text(encoding="utf-8")
        self.assertIn("EXAMENVERWERKER_SKIP_AUTO_UPDATE=1", test_launcher)
        self.assertIn('if not "%EXAMENVERWERKER_SKIP_AUTO_UPDATE%"=="1"', batch)
        self.assertIn("CandidatePort", powershell)
        self.assertIn("-m examenverwerker.launcher", batch)
        self.assertIn("-m examenverwerker.launcher", powershell)
        self.assertNotIn('start "" "http://127.0.0.1:%APP_PORT%/', batch)
        self.assertNotIn('Start-Process "http://127.0.0.1:$Port/', powershell)
        launcher = (root / "examenverwerker" / "launcher.py").read_text(encoding="utf-8")
        self.assertIn("while not server.started", launcher)
        self.assertLess(launcher.index("while not server.started"), launcher.index("webbrowser.open"))
        package_version = (root / "examenverwerker" / "__init__.py").read_text(encoding="utf-8")
        version_match = re.search(r'__version__\s*=\s*["\'](?P<version>\d+\.\d+\.\d+)["\']', package_version)
        self.assertIsNotNone(version_match, "De applicatie moet één parseerbare canonieke versiebron hebben.")
        version = version_match.group("version")
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        readme = (root / "README.md").read_text(encoding="utf-8")
        workflow = (root.parent.parent / ".github" / "workflows" / "examenverwerker-019.yml").read_text(encoding="utf-8")
        smoke_test = (root / "tools" / "windows_smoke_test.ps1").read_text(encoding="utf-8")
        repair_script = (root / "tools" / "repair-analysis-ui.ps1").read_text(encoding="utf-8")
        self.assertNotRegex(batch, r"Examenverwerker\s+\d+\.\d+\.\d+")
        self.assertNotRegex(powershell, r"Examenverwerker\s+\d+\.\d+\.\d+")
        self.assertIn("$versionFile = Join-Path $appRoot 'examenverwerker\__init__.py'", smoke_test)
        self.assertIn("$expectedVersion = $versionMatch.Groups['version'].Value", smoke_test)
        self.assertIn("start.bat", smoke_test)
        self.assertIn("@('/d', '/c', 'start.bat')", smoke_test)
        self.assertIn('__version__ = "0.20.0"', smoke_test)
        self.assertIn("Automatische update toegepast:", smoke_test)
        self.assertIn("EXAMENVERWERKER_DATA", smoke_test)
        self.assertNotIn("'start-test.bat'", smoke_test)
        self.assertIn(r"(?<version>\d+\.\d+\.\d+)", repair_script)
        self.assertIn("$expectedVersion = $versionMatch.Groups['version'].Value", repair_script)
        self.assertIn("examenverwerker-<versie>-portable", readme)
        self.assertNotRegex(readme, r"examenverwerker-\d+\.\d+\.\d+-portable")
        self.assertIn('$version = & python -c "from examenverwerker import __version__; print(__version__)"', workflow)
        self.assertIn('$packageDirectory = Join-Path $env:RUNNER_TEMP "examenverwerker-$version"', workflow)
        self.assertIn("steps.package.outputs.version", workflow)
        self.assertIn("Remove-Item -Force (Join-Path $packageDirectory 'start-test.bat')", workflow)
        self.assertEqual(html.count("__APP_VERSION__"), 4)
        self.assertIn('html.replace("__APP_VERSION__", __version__)', backend)
        self.assertIn("version=__version__", backend)
        self.assertIn("Cache-Control", backend)


    def test_browser_lifecycle_waits_for_server_and_closes_after_last_tab(self):
        root = Path(__file__).parents[1]
        js = APP_JS.read_text(encoding="utf-8")
        backend = (root / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        sessions = (root / "examenverwerker" / "browser_sessions.py").read_text(encoding="utf-8")
        launcher = (root / "examenverwerker" / "launcher.py").read_text(encoding="utf-8")
        batch = (root / "start.bat").read_text(encoding="utf-8")
        powershell = (root / "start.ps1").read_text(encoding="utf-8")

        self.assertIn("-m examenverwerker.launcher", batch)
        self.assertIn("-m examenverwerker.launcher", powershell)
        self.assertNotIn('start "" "http://127.0.0.1:%APP_PORT%/', batch)
        self.assertNotIn('Start-Process "http://127.0.0.1:$Port/', powershell)
        self.assertIn("while not server.started", launcher)
        self.assertLess(launcher.index("while not server.started"), launcher.index("webbrowser.open"))

        self.assertIn("startBrowserSessionLifecycle();", js)
        self.assertIn("window.addEventListener('pagehide', disconnect", js)
        self.assertIn("navigator.sendBeacon", js)
        self.assertIn("setInterval(heartbeat, 15000)", js)
        self.assertIn('@app.post("/api/runtime/browser-session/connect")', backend)
        self.assertIn('@app.post("/api/runtime/browser-session/disconnect")', backend)
        self.assertIn("heartbeat_timeout: float | None = None", sessions)
        self.assertIn("Heartbeat age is not proof that a browser tab has closed", sessions)
        self.assertIn("shutdown_grace: float = 15.0", sessions)
        self.assertIn("registry.should_shutdown()", launcher)

    def test_learning_analysis_reuses_unchanged_exam_visual_audits(self):
        root = Path(__file__).parents[1]
        backend = (root / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        visual = (root / "examenverwerker" / "visual_boundary_audit.py").read_text(encoding="utf-8")
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("previous_visual_audit = previous_package.get", backend)
        self.assertIn('generated_now.strftime("%Y%m%dT%H%M%S%fZ")', backend)
        self.assertIn('_SAFE_ANALYSIS_STAMP = re.compile(r"^[0-9]{8}T[0-9]{12}Z$")', visual)
        self.assertIn("previous_audit=previous_visual_audit", backend)
        self.assertIn("def _backfill_manual_fragment_learning(", backend)
        self.assertIn("previous_audit: dict[str, Any] | None = None", backend)
        self.assertIn("_visual_audit_input_signature(", backend)
        self.assertIn('"unchanged_documents_skipped": 0', backend)
        self.assertNotIn("backfill_input_signature", backend)
        self.assertIn("def _visual_audit_input_signature", visual)
        self.assertIn("analysis_input_signature", visual)
        self.assertIn("shutil.copyfile(old_overlay, new_overlay)", visual)
        self.assertIn('"reused_image_count": reused_image_count', visual)
        self.assertIn('"recomputed_image_count": max(0, len(items) - reused_image_count)', visual)
        self.assertIn("visual_reused_image_count", backend)
        self.assertIn("visual_recomputed_image_count", backend)
        self.assertIn("ongewijzigde documenten overgeslagen", js)
        self.assertIn("afbeeldingen hergebruikt", js)

    def test_analysis_button_is_in_library_and_backend_route_is_available(self):
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        self.assertIn('id="runLearningAnalysis"', html)
        self.assertIn('id="learningAnalysisMessage"', html)
        self.assertIn("Analyseer en synchroniseer automatisch", html)
        self.assertIn("$('#runLearningAnalysis')", js)
        self.assertIn("api('/api/learning/analyse'", js)
        self.assertIn("boundary_feedback_backfill", js)
        self.assertIn("feedback_records_added", js)
        self.assertIn('@app.post("/api/learning/analyse")', backend)
        self.assertIn("def _backfill_manual_fragment_learning", backend)
        for document_type in (
            '"opgaven"', '"uitwerkbijlage"',
            '"correctievoorschrift"', '"aanvulling_correctievoorschrift"',
        ):
            self.assertIn(document_type, backend)

    def test_library_analysis_panel_matches_sync_panel_spacing(self):
        css = APP_CSS.read_text(encoding="utf-8")
        marker = "/* Bibliotheek: analysepaneel volgt de ruimtelijke opmaak van synchronisatiepaneel. */"
        self.assertIn(marker, css)
        layout = css.split(marker, 1)[1]
        self.assertIn(".learning-analysis-panel {", layout)
        self.assertIn("margin-top: 20px;", layout)
        self.assertIn("padding: 22px 26px;", layout)
        self.assertIn(".learning-analysis-panel { padding: 18px; }", layout)

    def test_updater_manages_html_templates(self):
        updater = (ROOT / "examenverwerker" / "auto_update.py").read_text(encoding="utf-8")
        self.assertIn('"static", "templates", "tools"', updater)
        from examenverwerker.auto_update import _is_managed_program_file
        self.assertTrue(_is_managed_program_file("templates/index.html"))
        self.assertFalse(_is_managed_program_file("data/examenverwerker.sqlite3"))


    def test_manual_analysis_repair_script_is_guarded_and_defaults_to_main_release(self):
        repair = (ROOT / "tools" / "repair-analysis-ui.ps1").read_text(encoding="utf-8")
        self.assertIn("EXAMENVERWERKER_REPAIR_BRANCH", repair)
        self.assertIn("else { 'main' }", repair)
        self.assertIn("$expectedDefaultBranchLine = 'DEFAULT_BRANCH = \"main\"'", repair)
        updater = (ROOT / "examenverwerker" / "auto_update.py").read_text(encoding="utf-8")
        self.assertIn("EXAMENVERWERKER_UPDATE_BRANCH", updater)
        self.assertIn(r"templates\index.html", repair)
        self.assertIn(r"examenverwerker\auto_update.py", repair)
        self.assertIn(r"examenverwerker/question_fragments.py", repair)
        self.assertIn("_serialize_fragment_generation_by_destination", repair)
        self.assertIn("if ($state.rollback_pin)", repair)
        self.assertIn("repair-backups", repair)
        self.assertIn("HERSTEL GESLAAGD", repair)
        self.assertIn('id="runLearningAnalysis"', repair)
        self.assertIn(r"(?<version>\d+\.\d+\.\d+)", repair)
        # Het herstel raakt alleen geselecteerde programmabestanden.
        # Data- en synchronisatiemappen mogen nooit doelpad van een wijziging zijn.
        self.assertNotIn("Join-Path $appRoot 'data'", repair)
        self.assertNotIn("Join-Path $appRoot 'synced-data'", repair)
        self.assertNotIn("Join-Path $appRoot 'test-data'", repair)
        self.assertNotIn("examenverwerker.sqlite3", repair)
        self.assertIn("raw.githubusercontent.com", repair)
        self.assertNotIn("api.github.com", repair)


    def test_manual_update_recovery_scripts_use_main_default_and_safe_branch_override(self):
        root = Path(__file__).parents[1]
        enable = (root / "enable-auto-updates.ps1").read_text(encoding="utf-8")
        resume = (root / "resume-auto-updates.ps1").read_text(encoding="utf-8")
        self.assertIn("else { 'main' }", enable)
        self.assertIn('else { "main" }', resume)
        for script in (enable, resume):
            self.assertIn("EXAMENVERWERKER_UPDATE_BRANCH", script)
            self.assertIn('DEFAULT_BRANCH = "main"', script)
            self.assertIn("auto_update.bootstrap.tmp", script)
            self.assertIn("_VERSION_PATTERN", script)
            self.assertIn("($Branch -split '/') -contains '..'", script)
            self.assertNotIn("bouw/examenverwerker-0.21-erratum-score", script)

    def test_import_bundle_key_groups_document_suffixes_after_removing_pdf_extension(self):
        js = APP_JS.read_text(encoding="utf-8")
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        helper = (ROOT / "static" / "import-bundles.js").read_text(encoding="utf-8")
        # De browser laadt de geïsoleerde bundelfunctie vóór app.js. Dezelfde
        # functie wordt afzonderlijk met Node.js getest op echte bestandsnamen.
        self.assertIn("window.ExamenImportBundles.importBundleKey(filename)", js)
        self.assertIn('src="/static/import-bundles.js?v=__APP_VERSION__"', html)
        self.assertIn("pdf$/i", helper)
        self.assertIn("-(?:o|u|c|a)", helper)
        self.assertIn("c-a", helper)

    def test_metadata_stage_offers_document_removal_and_refreshes_workspace(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn('data-remove-document', js)
        self.assertIn("method:'DELETE'", js)
        self.assertIn("await openWorkspace(state.examId);", js)
        self.assertIn("exam.documents.length <= 1", js)

    def test_backend_document_removal_endpoint_has_safety_guards(self):
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        storage = (ROOT / "examenverwerker" / "storage.py").read_text(encoding="utf-8")
        self.assertIn('@app.delete("/api/exams/{exam_id}/documents/{document_id}")', backend)
        self.assertIn('if exam.get("confirmed")', backend)
        self.assertIn('len(exam.get("documents", [])) <= 1', backend)
        self.assertIn('def remove_document(self, exam_id: str, document_id: int)', storage)

    def test_context_group_cards_wrap_inside_inspector(self):
        css = APP_CSS.read_text(encoding="utf-8")
        for rule in [
            "#contextGroupSummary .context-group-card",
            "#contextGroupSummary .context-group-title",
            "overflow-wrap: anywhere;",
            "#contextGroupSummary .context-group-questions",
            "flex-wrap: wrap;",
            "#contextGroupSummary .context-group-question-card",
            "min-width: 0;",
        ]:
            self.assertIn(rule, css)

    def test_opgaven_stitched_image_is_loaded_with_fingerprint_and_visible_error(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn('id="stitchedImageLoadError"', js)
        self.assertIn("img.addEventListener('error'", js)
        self.assertIn("new URL(result.image_url, window.location.href)", js)
        self.assertIn("imageUrl.searchParams.set('image', result.stitched_image_sha256", js)

    def test_opgaven_stitched_image_route_is_present(self):
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        self.assertIn('@app.get("/api/stitched-opgaven-images/{exam_id}/{filename}")', backend)
        self.assertIn('path = DATA / "exams" / exam_id / "derived" / "opgaven_stitched" / filename', backend)
        self.assertIn('if not path.is_file():', backend)
        self.assertIn('_load_or_build_stitched_exam(source, path, document["sha256"])', backend)
        self.assertIn('Bronbestand voor de examenafbeelding ontbreekt of is gewijzigd.', backend)

    def test_supplement_stitched_image_route_allows_fetching_png(self):
        # De review-API kan een afbeelding genereren, maar een aparte route-
        # whitelist moet diezelfde afbeelding ook aan de browser kunnen leveren.
        # Dit beschermt tegen het geval waarin een URL 404 geeft terwijl de
        # fragmentreview verder wel metadata voor die afbeelding ontvangt.
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        self.assertIn('"aanvulling_correctievoorschrift"} or filename != "exam-long.png"', backend)
        self.assertIn('/api/stitched-document-images/{exam_id}/{document_type}/{filename}', backend)

    def test_question_start_learning_highlights_risk_without_auto_rejecting(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        # Sterke negatieve historie valt op voor de docent, maar verandert
        # nooit automatisch de opgeslagen acceptatie van een kandidaat.
        self.assertIn("item.sequence_warning || item.learning_suspect", js)
        self.assertIn("item.learning_review_hint", js)
        self.assertIn("item.accepted ? 'checked' : ''", js)
        self.assertIn('candidate["learning_suspect"] = bool(strong_negative)', backend)
        self.assertIn('int(item.get("examples", 0)) >= 10', backend)
        self.assertIn('int(item.get("independent_exams", 0)) >= 5', backend)
        start = backend.index('candidate["learning_suspect"] = bool(strong_negative)')
        end = backend.index('result["learning_profile"] =', start)
        self.assertNotIn('candidate["accepted"] =', backend[start:end])

    def test_fragment_review_hides_question_cards_and_preserves_scroll(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertNotIn('class="context-group-questions"', js)
        self.assertIn("preservedImageScrollTop = imageScroll.scrollTop", js)
        self.assertIn("imageScroll.scrollTop = preservedImageScrollTop", js)
        self.assertIn("saveTimer = setTimeout(() => persistSelections().catch(() => {}), 90);", js)

    def test_fragment_review_displays_learning_counts(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("/fragment-learning-status", js)
        self.assertIn("fragmentLearningStatus", js)
        self.assertIn("minimaal 5 voorbeelden per kenmerk", js)
    def test_fragment_png_filename_is_content_addressed(self):
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        # Aangepaste crops krijgen een unieke URL, zodat de browser geen
        # verouderde afbeelding hergebruikt bij de daaropvolgende analyse.
        self.assertIn("crop_digest = hashlib.sha256(crop.tobytes()).hexdigest()[:12]", backend)
        self.assertIn("selected-question-{selection_index:02d}-{crop_digest}.png", backend)

    def test_recovery_reset_is_only_rendered_when_saved_selections_exist(self):
        js = APP_JS.read_text(encoding="utf-8")
        # De resetactie is gekoppeld aan een herstelwaarschuwing en aan
        # daadwerkelijk opgeslagen fragmenten; nieuwe examens krijgen haar niet.
        self.assertIn("result.selection_warning ?", js)
        self.assertIn('id="resetStitchedSelections"', js)
        self.assertIn("recoveryNeedsExplicitSave = Boolean(result.selection_warning);", js)
        self.assertIn("Oude grenzen wissen en opnieuw detecteren", js)

    def test_stitched_page_pieces_join_without_artificial_blank_gap(self):
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        self.assertIn("fragment_height = sum(piece.height for piece in page_pieces)", backend)
        self.assertIn("offset_y += piece.height", backend)




    def test_library_exposes_confirmed_delete_for_unpublished_workspaces(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        self.assertIn('data-delete-exam', js)
        self.assertIn("{method:'DELETE'}", js)
        self.assertIn('window.confirm(', js)
        self.assertIn('Alle bron-PDF', js)
        self.assertIn('@app.delete("/api/exams/{exam_id}")', backend)
        self.assertIn('if exam.get("published")', backend)
        self.assertIn('shutil.rmtree(exam_dir', backend)



    def test_manual_question_start_accepts_colon_suffixed_numbers(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn(r"/^(?:vraag\s*)?\d{1,2}[:.)]?$/i.test(word.text)", js)
        self.assertIn("x + 72", js)
        self.assertIn("const numberWord = (page.words || [])", js)

    def test_closed_type_change_triggers_redetection_without_overwriting_manual_options(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        analysis = (ROOT / "examenverwerker" / "question_analysis.py").read_text(encoding="utf-8")
        self.assertIn("/question-analysis/closed-options", js)
        self.assertIn("optionReviewState.has(number)", js)
        self.assertIn("closedDetectionRequest.get(number) !== requestId", js)
        self.assertIn('@app.post("/api/exams/{exam_id}/question-analysis/closed-options")', backend)
        # De route in main.py roept de herkenner aan; de helper zelf staat
        # in question_analysis.py. Controleer beide schakels op de juiste plek.
        self.assertIn("detect_closed_answer_options(text)", backend)
        self.assertIn("def detect_closed_answer_options", analysis)

    def test_closed_question_options_use_plain_editable_values_and_never_a_b_labels(self):
        js = APP_JS.read_text(encoding="utf-8")
        # Gesloten antwoordvormen hebben hun eigen tekstlijst, los van MC-labels.
        self.assertIn("closedAnswerOptionState", js)
        self.assertIn('data-closed-answer-option="${questionNumber}"', js)
        self.assertIn("Gesloten antwoordvorm:", js)
        self.assertIn("closedAnswerNumberRangeState", js)
        self.assertIn('data-closed-number-range="${questionNumber}"', js)
        self.assertIn("Nummerbereik (verplicht)", js)
        self.assertIn("required maxlength=\"9\"", js)
        self.assertIn("verplicht nummerbereik ontbreekt of is ongeldig", js)
        self.assertIn("closed_answer_number_range_detected", js)
        self.assertIn("closed_answer_options:closedAnswerOptions", js)
        self.assertIn("closed_answer_number_range:questionType === 'gesloten'", js)
        self.assertIn("parseClosedNumberRange", js)
        self.assertNotIn('class="analysis-option-letter">${option.letter}', js)
        self.assertNotIn("type === 'gesloten' && options.length > 0", js)
        # Echte meerkeuze gebruikt nog steeds het bestaande A-Z-aantalveld.
        self.assertIn("Laatste optie (A–Z)", js)
        self.assertIn("questionType === 'meerkeuze'", js)
        self.assertIn("({letter:option.letter})", js)

    def test_stitched_scroll_sync_uses_document_fragment_anchors_not_percentages(self):
        js = APP_JS.read_text(encoding="utf-8")
        css = APP_CSS.read_text(encoding="utf-8")

        # De lange afbeelding en de gegroepeerde fragmentlijst hebben geen
        # vergelijkbare scrollhoogte. Synchronisatie moet daarom de actuele
        # documentpositie koppelen aan de bijbehorende fragmentkaart.
        self.assertIn('data-document-top="${Number(item.top)}"', js)
        self.assertIn("getDocumentYAtImageCenter", js)
        self.assertIn("closestEntryForDocumentY", js)
        self.assertIn("closestEntryForInspectorCenter", js)
        self.assertIn("programmaticScrollTargets", js)
        self.assertNotIn("source.scrollTop / sourceRange * targetRange", js)
        self.assertIn("overflow-anchor: none", css)

    def test_stitched_boundary_release_does_not_trigger_a_late_scroll_sync(self):
        js = APP_JS.read_text(encoding="utf-8")
        # Pointerup verwerkt de laatste grenspositie zonder nogmaals automatisch
        # te scrollen. Een korte guard voorkomt dat een laat scroll-event na
        # pointerup de afbeelding alsnog verplaatst.
        self.assertIn("applyBoundaryPointer(false)", js)
        self.assertIn("boundaryScrollSyncGuard = true", js)
        self.assertIn("suppressScrollSync || boundaryDrag || boundaryScrollSyncGuard", js)
        self.assertIn("cancelAnimationFrame(scrollSyncFrame)", js)

    def test_stitched_boundary_drag_is_coalesced_to_animation_frames(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("let boundaryDragFrame = 0;")
        end = js.index("const stopBoundaryDrag = event =>", start)
        drag = js[start:end]
        stop = js[end:js.index("overlay.addEventListener('pointerup', stopBoundaryDrag)", end)]

        # Een reeks snelle pointer-events mag maximaal één update per frame
        # uitvoeren. De laatste positie wordt bij pointerup nog verwerkt.
        self.assertIn("requestAnimationFrame(applyBoundaryPointer)", drag)
        self.assertIn("latestBoundaryPointerY", drag)
        self.assertNotIn("render()", drag)
        self.assertIn("cancelAnimationFrame(boundaryDragFrame)", stop)
        self.assertIn("applyBoundaryPointer(false)", stop)


    def test_github_sync_exposes_batch_progress_and_automatic_refresh(self):
        js = APP_JS.read_text(encoding="utf-8")
        html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        css = APP_CSS.read_text(encoding="utf-8")
        # Voortgang moet zonder handmatig verversen zichtbaar blijven en
        # na een fout de checkpointinformatie behouden.
        for element_id in [
            "githubSyncProgress", "githubSyncProgressBar",
            "githubSyncProgressLabel", "githubSyncProgressDetail",
        ]:
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn("window.setInterval(refreshGithubSyncStatus, 2500)", js)
        self.assertIn("status.completed_files", js)
        self.assertIn("status.remaining_files", js)
        self.assertIn("status.progress_percent", js)
        self.assertIn("status.uploaded_bytes", js)
        self.assertIn(".sync-progress progress", css)

    def test_cv_supplement_requires_explicit_processing_choice_and_exact_override_mapping(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("Kies een verwerking…", js)
        self.assertIn("decision.action?'':'selected'", js)
        self.assertIn("fragment.score_override_eligible", js)
        self.assertIn("Splits de vraagfragmenten", js)


    def test_erratum_score_override_is_shown_as_scoring_rule_not_exclusion(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("item.action === 'score_override'", js)
        self.assertIn("altijd ${item.score_points} scorepunten toekennen", js)
        self.assertIn("Dit is geen vraaguitsluiting.", js)
        self.assertIn("item.action === 'uitsluiten'", js)

    def test_clearing_mc_last_letter_clears_previous_option_labels(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("if (!lastLetter)", js)
        self.assertIn("optionState.set(number, [])", js)
        self.assertIn("notifyOptionChange(card)", js)

    def test_multiple_choice_save_payload_contains_only_the_option_letters(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("const questionType = card.querySelector", js)
        self.assertIn("questionType === 'meerkeuze'", js)
        # De serializer stuurt uitsluitend letters voor meerkeuze; gesloten
        # antwoorden worden apart als gewone tekstwaarden verstuurd.
        start = js.index("const options = questionType === 'meerkeuze'")
        end = js.index("// Stuur ook de oorspronkelijke automatische herkenning mee.", start)
        serializer = js[start:end]
        self.assertIn(".map(option => ({letter:option.letter}))", serializer)
        self.assertIn("const closedAnswerOptions = questionType === 'gesloten'", serializer)
        self.assertIn("closed_answer_options:closedAnswerOptions", js)
        self.assertNotIn("text:String(card.querySelector", serializer)

    def test_multiple_choice_editor_never_renders_answer_textareas(self):
        js = APP_JS.read_text(encoding="utf-8")
        # MC-vragen bewaren uitsluitend opeenvolgende labels. De enige
        # handmatige correctie is de laatste letter, niet de optie-inhoud.
        self.assertIn("const options = question.question_type === 'meerkeuze'", js)
        self.assertIn("const closedAnswerOptionState = new Map", js)
        self.assertIn('data-closed-answer-option="${questionNumber}"', js)
        self.assertIn("host.hidden = true", js)
        self.assertIn("host.replaceChildren()", js)
        self.assertIn("data-option-count", js)
        self.assertIn("Laatste optie (A–Z)", js)
        # De gesloten waarden worden als input getoond; de MC-editor bevat
        # geen antwoordtekstvelden of A/B-categorielabels.


    def test_option_review_state_is_initialized_and_restored_before_step_five_save(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("const optionState = new Map(result.questions.map")
        end = js.index("const closedDetectionRequest", start)
        setup = js[start:end]

        # Stap 5 gebruikt deze set in de eventhandlers én in collect(). De
        # set moet dus bij het openen bestaan en eerder opgeslagen handmatige
        # correcties herstellen voordat een docent opnieuw opslaat.
        self.assertIn("const optionReviewState = new Set(", setup)
        self.assertIn("question.options_reviewed === true", setup)
        self.assertIn("Number(question.question_number)", setup)
        self.assertIn("options_reviewed:questionType === 'meerkeuze' && optionReviewState.has(number)", js)
        self.assertIn("closed_answer_options_reviewed:closedAnswerReviewState.has(number)", js)
        self.assertIn("const closedAnswerReviewState = new Set(", setup)
        self.assertLess(setup.index("const optionState"), setup.index("const optionReviewState"))



    def test_fragment_review_hides_unused_description_and_numeric_boundary_fields(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("async function renderStitchedOpgavenStage")
        end = js.index("async function renderQuestionFragmentsStage", start)
        editor = js[start:end]
        self.assertNotIn('id="fragmentLabel"', editor)
        self.assertNotIn('id="fragmentTop"', editor)
        self.assertNotIn('id="fragmentBottom"', editor)
        self.assertNotIn("Omschrijving (optioneel)", editor)
        self.assertNotIn("Bovengrens (witte regel", editor)
        self.assertNotIn("Ondergrens (witte regel", editor)
        # De bestaande visuele selectie en sleepbediening blijven beschikbaar.
        self.assertIn("applyBoundaryPointer", editor)
        self.assertIn("snapBoundary(", editor)

    def test_cv_supplement_replace_explains_and_shows_visual_comment_replacement(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("async function renderCvSupplementStage")
        end = js.index("async function renderAnswersStage", start)
        stage = js[start:end]
        self.assertIn("data-supplement-help", stage)
        self.assertIn("updateActionHelp", stage)
        self.assertIn("Opmerking(en)-sectie wordt uit het definitieve CV-fragment geknipt", stage)

        answers_start = js.index("async function renderAnswersStage")
        answers_end = js.index("async function renderRelationsStage", answers_start)
        answers = js[answers_start:answers_end]
        self.assertIn("/answers/automatic-complete", answers)
        self.assertNotIn("data-answer-text", answers)
        self.assertNotIn("answer_text", answers)

        snippets_start = js.index("async function renderSnippetsStage")
        snippets_end = js.index("/* De integrale eindcontrole", snippets_start)
        snippets = js[snippets_start:snippets_end]
        self.assertIn("/snippets/review", snippets)
        self.assertIn("/steps/snippets/complete", snippets)
        self.assertNotIn("data-context-from", snippets)
        self.assertNotIn("data-context-to", snippets)

    def test_automatic_snippet_data_keeps_cv_and_supplement_sources_separate(self):
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = backend.index("def get_snippets")
        end = backend.index("def _record_snippet_learning_feedback", start)
        snippets = backend[start:end]
        self.assertIn('"correctievoorschrift": cv', snippets)
        self.assertIn('"cv_aanvulling_document": supplement_document', snippets)
        self.assertIn('"snippets": supplement_snippets', snippets)

    def test_snippet_stage_reuses_step_three_context_titles_without_prompting(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("async function renderSnippetsStage")
        end = js.index("/* De integrale eindcontrole", start)
        stage = js[start:end]
        self.assertIn("${escapeHtml(context.title || 'Context')}", stage)
        self.assertNotIn("data-context-title", stage)
        self.assertNotIn("Contexttitel", stage)
        self.assertNotIn("context.label", stage)
        self.assertNotIn("Automatisch contextvoorstel", stage)
        self.assertNotIn("herkenbare inhoudelijke titel", stage)
        self.assertIn("/snippets/review", stage)
        self.assertIn("/steps/snippets/complete", stage)
        self.assertNotIn("data-context-from", stage)
        self.assertNotIn("data-context-to", stage)

    def test_cross_page_context_group_association_is_separate_from_fragment_geometry(self):
        fragments = (
            ROOT / "examenverwerker" / "question_fragments.py"
        ).read_text(encoding="utf-8")
        context_logic = (
            ROOT / "examenverwerker" / "context_detection.py"
        ).read_text(encoding="utf-8")
        main = (
            ROOT / "examenverwerker" / "main.py"
        ).read_text(encoding="utf-8")

        # De fysieke contextfragmenten blijven per PDF-pagina begrensd.
        self.assertIn('if not previous_page or previous_page != following_page:', fragments)
        self.assertIn('"page_number": gap["page_number"],', fragments)
        # Alleen de semantische koppeling kan over pagina's doorlopen.
        self.assertIn("def assign_context_group_question_numbers(", context_logic)
        self.assertIn("assign_context_group_question_numbers(", main)
        self.assertIn("_stitched_context_selection_starts_new_group(", main)
        self.assertIn("top/bottom blijven", main)


    def test_stitched_context_inspector_uses_explicit_group_id_and_full_question_range(self):
        js = APP_JS.read_text(encoding="utf-8")
        render_start = js.index("const render = () => {", js.index("async function renderStitchedOpgavenStage"))
        start = js.index("const contextGroups = new Map();", render_start)
        end = js.index("const orderedContextGroups", start)
        grouping = js[start:end]

        # New fragments can belong to one context while their local question
        # ranges do not overlap. The explicit group ID must therefore win.
        self.assertIn("entry.item.context_group_id", grouping)
        self.assertIn("context_group_question_numbers", grouping)
        self.assertIn("hasExplicitQuestionRange", grouping)
        self.assertIn("addQuestionNumbers(group.questionNumbers, explicitRange)", grouping)
        # Legacy records without group metadata retain the overlap fallback.
        self.assertIn("legacyEntries", grouping)
        self.assertIn("questionSetsOverlap", grouping)
        self.assertIn("legacyEntries.length", grouping)
        self.assertNotIn("left < contextSelections.length", grouping)

    def test_snippet_publication_reconstructs_legacy_context_groups_without_mutating_local_links(self):
        main = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = main.index("def get_snippets(")
        end = main.index("def _record_snippet_learning_feedback", start)
        snippets = main[start:end]

        # Old completed exams may not have saved context_group_id metadata.
        # Reconstruct it in memory with the same PDF heading detection as step 3.
        self.assertIn("stitched_selections = [", snippets)
        self.assertIn("_stitched_context_selection_starts_new_group(", snippets)
        self.assertIn("assign_context_group_question_numbers(", snippets)
        self.assertIn("target_context_ids=set()", snippets)
        # Reconstruct the group before the anchor's complete range is used
        # for the published context image.
        self.assertLess(
            snippets.index("assign_context_group_question_numbers("),
            snippets.index("context_question_numbers_for_publication("),
        )

    def test_context_group_titles_prefer_explicit_group_metadata(self):
        main = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = main.index("def _context_group_titles_for_selections")
        end = main.index("def _nearest_white_row", start)
        logic = main[start:end]
        self.assertIn("explicit_groups", logic)
        self.assertIn("context_group_id", logic)
        self.assertIn("legacy_items", logic)
        self.assertIn("overlapkoppeling", logic)

    def test_completed_step_inspection_does_not_reopen_step_until_actual_edit(self):
        js = APP_JS.read_text(encoding="utf-8")
        list_start = js.index("function renderWorkflowStepList()")
        list_end = js.index("function renderWorkspace()", list_start)
        workflow_list = js[list_start:list_end]
        start = list_end
        end = js.index("\nfunction renderMetadataStage()", start)
        workspace = js[start:end]
        self.assertIn("state.inspectStepKey", workspace)
        self.assertIn("data-inspect-step", workflow_list)
        self.assertIn("async function returnToCurrentWorkflowStep()", js)
        self.assertIn("returnToCurrentWorkflowStep", js)
        self.assertIn("Afgerond · klik om te bekijken", workflow_list)
        self.assertNotIn("/steps/${key}/reopen", workspace + workflow_list)
        self.assertIn("activeStep?.key === 'opgaven_starts'", workspace)
        self.assertIn("panel?._stageAutoSaveIsDirty?.()", workflow_list)

    def test_metadata_inspection_skips_unchanged_draft_saves(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("function renderMetadataStage")
        end = js.index("async function showPreview", start)
        stage = js[start:end]
        self.assertIn("const hasMetadataDraftChanges = () =>", stage)
        self.assertIn("if (!force && !hasMetadataDraftChanges()) return null;", stage)
        self.assertIn("if (hasMetadataDraftChanges()) saveMetadataDraft().catch(() => {});", stage)
        self.assertIn("panel._stageAutoSaveIsDirty = hasMetadataDraftChanges;", stage)
        self.assertIn("panel._stageAutoSaveFlush = () => saveMetadataDraft(true);", stage)

    def test_generic_stage_autosave_skips_unchanged_form_and_pagehide(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("function bindStageAutoSave(")
        end = js.index("/* De afrondknop", start)
        binder = js[start:end]
        self.assertIn("const snapshot = () =>", binder)
        self.assertIn("const isDirty = () => snapshot() !== savedSnapshot", binder)
        self.assertIn("if (!force && !isDirty()) return saveChain;", binder)
        self.assertIn("if (!force && !isDirty()) return null;", binder)
        self.assertIn("panel._stageAutoSaveIsDirty = isDirty;", binder)
        self.assertIn("panel._stageAutoSaveFlush = () => saveNow(true);", binder)
        self.assertIn("const flushOnHide = () => saveNow(false)", binder)

    def test_question_start_inspection_does_not_post_unchanged_candidates(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("async function renderQuestionStartsStage")
        end = js.index("async function renderStitchedOpgavenStage", start)
        stage = js[start:end]
        self.assertIn("const hasUnsavedStartChanges = () => startReviewSnapshot() !== lastSavedStartSnapshot;", stage)
        self.assertIn("if (!hasUnsavedStartChanges()) {", stage)
        self.assertIn("saved || lastSavedStartResponse || saveReview()", stage)
        self.assertIn("panel._stageAutoSaveIsDirty = hasUnsavedStartChanges;", stage)
        self.assertIn("panel._stageAutoSaveCleanup = () =>", stage)

    def test_final_review_restores_question_by_question_interface(self):
        js = APP_JS.read_text(encoding="utf-8")
        main = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = js.index("async function renderFinalReviewStage")
        end = js.index("async function renderPublicationStage", start)
        stage = js[start:end]
        self.assertIn("/final-review/review", stage)
        self.assertIn("visited.add(question.question_number)", stage)
        self.assertIn("data-final-jump", stage)
        self.assertIn("previousFinalQuestion", stage)
        self.assertIn("nextFinalQuestion", stage)
        self.assertIn("saveFinalReview", stage)
        self.assertIn("mark_all_reviewed: true", stage)
        self.assertIn("data-final-note", stage)
        self.assertIn("Antwoord / beoordelingscriteria", stage)
        self.assertIn("question.answer_text", stage)
        self.assertIn("Herstelmogelijkheden voor deze vraag", stage)
        self.assertIn("/steps/eindcontrole/complete", stage)
        self.assertNotIn("data-final-reviewed", stage)
        self.assertNotIn("bindStageAutoSave(panel, save", stage)
        self.assertNotIn("/final-review/automatic-complete", stage)
        self.assertIn('"answer_text": answer.get("answer_text", "")', main)
        legacy_route = main.split('def complete_final_review_automatically', 1)[1]
        self.assertIn("raise HTTPException(\n        409", legacy_route)
        self.assertIn("De integrale eindcontrole is handmatig", legacy_route)

    def test_first_page_preview_scrolls_into_view(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("async function showPreview")
        end = js.index("async function confirmMetadata", start)
        preview = js[start:end]
        self.assertIn("scrollIntoView", preview)
        self.assertIn("requestAnimationFrame", preview)
        self.assertIn("addEventListener('load'", preview)

    def test_stitched_fragment_inspection_skips_noop_hide_save_and_cleans_listeners(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("function renderStitchedOpgavenStage")
        end = js.index("async function renderQuestionFragmentsStage", start)
        stage = js[start:end]
        self.assertIn("const hasSelectionChanges = () => selectionSnapshot() !== lastSavedSelectionSnapshot;", stage)
        self.assertIn("if (!explicitRecoverySave && !hasSelectionChanges())", stage)
        self.assertIn("if (completingStep || recoveryNeedsExplicitSave || !hasSelectionChanges()) return;", stage)
        self.assertIn("panel._stageAutoSaveIsDirty = hasSelectionChanges;", stage)
        self.assertIn("panel._stageAutoSaveCleanup = () =>", stage)
        self.assertIn("document.removeEventListener('visibilitychange', onVisibilityChange);", stage)
        self.assertIn("window.removeEventListener('pagehide', saveOnHide);", stage)


    def test_answers_stage_names_and_refreshes_exact_missing_question_start_step(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        domain = (ROOT / "examenverwerker" / "domain.py").read_text(encoding="utf-8")
        fragment_loader = backend.split("def _load_document_fragments", 1)[1].split(
            "def get_document_question_fragments", 1
        )[0]
        self.assertIn("STORE.restore_step_if_unchanged(exam_id, starts_step_key)", fragment_loader)
        self.assertIn("changed_question_start_details(", fragment_loader)
        self.assertIn("changed_question_start_numbers(", fragment_loader)
        self.assertIn('"changed_question_starts": changed_details', fragment_loader)
        self.assertIn('"step_key": starts_step_key', fragment_loader)
        self.assertIn('"changed_question_numbers": changed_numbers', fragment_loader)
        self.assertIn('"Vraagstarts correctievoorschrift"', domain)
        stage_start = js.index("async function renderAnswersStage")
        stage_end = js.index("async function renderRelationsStage", stage_start)
        stage = js[stage_start:stage_end]
        self.assertIn("if (error.detail?.step_key)", stage)
        self.assertIn("state.workflowNotice = error.message;", stage)
        self.assertIn("await openWorkspace(state.examId);", stage)

    def test_question_start_save_immediately_updates_workflow_status_and_requires_reapproval(self):
        js = APP_JS.read_text(encoding="utf-8")
        backend = (ROOT / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        start = js.index("async function renderQuestionStartsStage")
        end = js.index("async function renderStitchedOpgavenStage", start)
        stage = js[start:end]
        self.assertIn("const describeStartSave = saved =>", stage)
        self.assertIn("state.exam = await api(`/api/exams/${state.examId}`);", stage)
        self.assertIn("renderWorkflowStepList();", stage)
        self.assertIn("staat nu op niet-afgerond en is daarom niet groen", stage)
        self.assertIn("flushStartAutosave(true)", stage)
        self.assertIn("Vraagstarts goedkeuren en doorgaan", stage)
        start_backend = backend.split("def _save_document_question_start_review", 1)[1].split(
            "@app.get(\"/api/exams/{exam_id}/question-starts\")", 1
        )[0]
        self.assertIn('"step_status": "complete" if same_approved_candidates else "pending"', start_backend)
        self.assertIn("Review als concept opgeslagen.", start_backend)

    def test_question_start_explicit_save_returns_response_even_without_field_changes(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("async function renderQuestionStartsStage")
        end = js.index("async function renderStitchedOpgavenStage", start)
        stage = js[start:end]
        self.assertIn("let lastSavedStartResponse = null;", stage)
        self.assertIn("saved || lastSavedStartResponse || saveReview()", stage)
        self.assertIn("const flushStartAutosave = (requireResponse = false)", stage)
        self.assertIn("await flushStartAutosave(true)", stage)

    def test_all_generic_autosaves_refresh_server_workflow_status_after_real_changes(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("async function refreshWorkflowStepStatuses()", js)
        self.assertIn("state.exam = await api(`/api/exams/${state.examId}`);", js)
        self.assertIn("renderWorkflowStepList();", js)
        self.assertIn("function bindStageAutoSave(panel, save, statusSelector, stepKey = null)", js)
        self.assertIn("if (stepKey) {", js)
        self.assertIn("await refreshWorkflowStepStatuses();", js)
        for key in ("cv_aanvulling", "relaties", "stepKey", "opgaven_analyse"):
            self.assertRegex(
                js,
                r"bindStageAutoSave\([^;]*" + re.escape(key) + r"[^;]*\);",
            )
        # Antwoorden en snippets worden zonder handmatige conceptreview afgerond.
        self.assertIn("/answers/automatic-complete", js)
        self.assertIn("/snippets/review", js)
        self.assertIn("/steps/snippets/complete", js)

    def test_stitched_and_final_review_autosaves_refresh_the_workflow_sidebar(self):
        js = APP_JS.read_text(encoding="utf-8")
        stitched_start = js.index("function renderStitchedOpgavenStage")
        stitched_end = js.index("async function renderQuestionFragmentsStage", stitched_start)
        stitched = js[stitched_start:stitched_end]
        self.assertIn("await refreshWorkflowStepStatuses();", stitched)
        self.assertIn("stap staat ter hercontrole open", stitched)

        final_start = js.index("async function renderFinalReviewStage")
        final_end = js.index("async function renderPublicationStage", final_start)
        final_review = js[final_start:final_end]
        self.assertIn("panel._stageAutoSaveFlush = () => saveDraft(true)", final_review)
        self.assertIn("panel._stageAutoSaveIsDirty = hasUnsavedChanges", final_review)
        self.assertIn("document.addEventListener('visibilitychange', saveWhenHidden)", final_review)
        self.assertIn("/final-review/review", final_review)
        self.assertNotIn("/final-review/automatic-complete", final_review)
        self.assertIn("eindcontrole", final_review.lower())

    def test_workspace_surfaces_a_prerequisite_diagnostic_after_refresh(self):
        js = APP_JS.read_text(encoding="utf-8")
        start = js.index("function renderWorkspace()")
        end = js.index("\nfunction renderMetadataStage()", start)
        workspace = js[start:end]
        self.assertIn("else if (state.workflowNotice)", workspace)
        self.assertIn("escapeHtml(state.workflowNotice)", workspace)
        self.assertIn("dismissWorkflowNotice", workspace)



if __name__ == "__main__":
    unittest.main()
