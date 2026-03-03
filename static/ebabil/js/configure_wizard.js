/* EBABIL FORCE — Configure Wizard JS */

document.addEventListener('DOMContentLoaded', function () {
    const wizard = {
        currentStep: 1,
        selectedCategory: null,
        selectedScenario: null,
        selectedPreset: null,
        scenarioData: null,
        presetData: null,
    };

    // ── Step Navigation ──────────────────────────────────────

    function goToStep(step) {
        // Validate before advancing
        if (step > wizard.currentStep) {
            if (wizard.currentStep === 1 && !wizard.selectedScenario) return;
            if (wizard.currentStep === 2 && !wizard.selectedPreset) return;
        }

        wizard.currentStep = step;

        // Update step indicators
        document.querySelectorAll('.wizard-step').forEach(function (el) {
            const s = parseInt(el.dataset.step);
            el.classList.remove('active', 'completed');
            if (s === step) el.classList.add('active');
            else if (s < step) el.classList.add('completed');
        });

        // Show active panel
        document.querySelectorAll('.wizard-panel').forEach(function (el) {
            el.classList.remove('active');
        });
        const panel = document.getElementById('wizard-step-' + step);
        if (panel) panel.classList.add('active');

        // If step 3, populate parameters
        if (step === 3) populateParameters();
        // If step 4, populate summary
        if (step === 4) populateSummary();
    }

    // Step indicator clicks
    document.querySelectorAll('.wizard-step').forEach(function (el) {
        el.addEventListener('click', function () {
            const step = parseInt(this.dataset.step);
            if (step <= wizard.currentStep || this.classList.contains('completed')) {
                goToStep(step);
            }
        });
    });

    // Nav buttons
    document.querySelectorAll('[data-wizard-next]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            goToStep(wizard.currentStep + 1);
        });
    });

    document.querySelectorAll('[data-wizard-prev]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            goToStep(wizard.currentStep - 1);
        });
    });

    // ── Step 1: Category & Scenario Selection ────────────────

    // Category cards
    document.querySelectorAll('.category-card').forEach(function (card) {
        card.addEventListener('click', function () {
            const slug = this.dataset.slug;
            wizard.selectedCategory = slug;
            wizard.selectedScenario = null;

            document.querySelectorAll('.category-card').forEach(function (c) {
                c.classList.remove('selected');
            });
            this.classList.add('selected');

            // Show scenarios for this category
            document.querySelectorAll('.scenario-group').forEach(function (g) {
                g.style.display = g.dataset.category === slug ? 'block' : 'none';
            });

            // Clear scenario selection
            document.querySelectorAll('.scenario-card').forEach(function (c) {
                c.classList.remove('selected');
            });

            updateNextButton();
        });
    });

    // Scenario cards
    document.querySelectorAll('.scenario-card').forEach(function (card) {
        card.addEventListener('click', function () {
            wizard.selectedScenario = parseInt(this.dataset.id);

            document.querySelectorAll('.scenario-card').forEach(function (c) {
                c.classList.remove('selected');
            });
            this.classList.add('selected');

            // Fetch full scenario data
            fetch('/runner/api/scenarios/' + wizard.selectedScenario + '/')
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    wizard.scenarioData = data;
                    updateNextButton();
                });
        });
    });

    // ── Step 2: Preset Selection ─────────────────────────────

    document.querySelectorAll('.preset-card').forEach(function (card) {
        card.addEventListener('click', function () {
            wizard.selectedPreset = parseInt(this.dataset.id);

            document.querySelectorAll('.preset-card').forEach(function (c) {
                c.classList.remove('selected');
            });
            this.classList.add('selected');

            // Store preset data from data attributes
            wizard.presetData = {
                id: wizard.selectedPreset,
                name_tr: this.dataset.name,
                tier: parseInt(this.dataset.tier),
                algorithm: this.dataset.algorithm,
                population_size: parseInt(this.dataset.population),
                max_generations: parseInt(this.dataset.generations),
                estimated_time: this.dataset.time,
            };

            updateNextButton();
        });
    });

    // ── Step 3: Parameter Population ─────────────────────────

    function populateParameters() {
        if (!wizard.scenarioData || !wizard.presetData) return;

        var s = wizard.scenarioData;
        var p = wizard.presetData;

        // General params
        setText('param-scenario', s.name_tr);
        setText('param-preset', p.name_tr);
        setText('param-algorithm', p.algorithm.toUpperCase());
        setText('param-population', p.population_size);
        setText('param-generations', p.max_generations);
        setText('param-time', p.estimated_time);

        // Scenario params
        setText('param-profile', s.mission_profile);
        setText('param-mach', 'M ' + s.mach_number);
        setText('param-altitude', s.cruise_altitude_m + ' m');
        setText('param-engine', s.engine_preset);
        setText('param-threat', s.threat_model);
        setText('param-panel', s.panel_count_wing);
        setText('param-viscous', s.viscous_correction);
        setText('param-constraints', s.total_constraints);

        // Module toggles
        var modules = [
            { key: 'stealth', field: 'mod_stealth' },
            { key: 'engine_cycle', field: 'mod_engine_cycle' },
            { key: 'control', field: 'mod_control' },
            { key: 'combat', field: 'mod_combat' },
            { key: 'mission', field: 'mod_mission' },
            { key: 'advanced_structures', field: 'mod_advanced_structures' },
        ];

        modules.forEach(function (m) {
            var el = document.querySelector('.module-toggle[data-module="' + m.key + '"]');
            if (el) {
                if (s[m.field]) {
                    el.classList.add('active');
                } else {
                    el.classList.remove('active');
                }
            }
        });

        // Set hidden form values
        setVal('id_scenario', s.id);
        setVal('id_preset', p.id);

        // Generate default name
        var nameInput = document.getElementById('id_name');
        if (nameInput && !nameInput.value) {
            var d = new Date();
            nameInput.value = s.slug.toUpperCase().replace(/-/g, '_') + '_' +
                d.getFullYear() + '_T' + p.tier;
        }
    }

    // ── Step 4: Summary ──────────────────────────────────────

    function populateSummary() {
        if (!wizard.scenarioData || !wizard.presetData) return;

        var s = wizard.scenarioData;
        var p = wizard.presetData;

        setText('summary-scenario', s.name_tr);
        setText('summary-category', s.category);
        setText('summary-profile', s.mission_profile);
        setText('summary-mach', 'M ' + s.mach_number);
        setText('summary-difficulty', '\u2605'.repeat(s.difficulty) + '\u2606'.repeat(5 - s.difficulty));
        setText('summary-modules', s.enabled_modules.length + ' modul');
        setText('summary-constraints', s.total_constraints + ' kisit');

        setText('summary-preset', 'Tier ' + p.tier + ': ' + p.name_tr);
        setText('summary-algorithm', p.algorithm.toUpperCase());
        setText('summary-population', p.population_size);
        setText('summary-generations', p.max_generations);
        setText('summary-time', p.estimated_time);

        var nameInput = document.getElementById('id_name');
        setText('summary-name', nameInput ? nameInput.value : '-');
    }

    // ── Customize Toggle ─────────────────────────────────────

    var customizeBtn = document.getElementById('customize-toggle');
    var customizeFields = document.getElementById('customize-fields');

    if (customizeBtn && customizeFields) {
        customizeBtn.addEventListener('click', function () {
            this.classList.toggle('active');
            customizeFields.classList.toggle('visible');
        });
    }

    // ── Utility Functions ────────────────────────────────────

    function setText(id, val) {
        var el = document.getElementById(id);
        if (el) el.textContent = val;
    }

    function setVal(id, val) {
        var el = document.getElementById(id);
        if (el) el.value = val;
    }

    function updateNextButton() {
        var btn1 = document.getElementById('btn-next-1');
        var btn2 = document.getElementById('btn-next-2');

        if (btn1) {
            btn1.disabled = !wizard.selectedScenario;
            btn1.classList.toggle('btn-primary', !!wizard.selectedScenario);
        }
        if (btn2) {
            btn2.disabled = !wizard.selectedPreset;
            btn2.classList.toggle('btn-primary', !!wizard.selectedPreset);
        }
    }

    // Initialize
    updateNextButton();
});
