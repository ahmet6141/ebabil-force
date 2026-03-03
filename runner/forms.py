"""Runner forms — optimization configuration wizard."""

from django import forms
from django.core.exceptions import ValidationError

from .models import MissionScenario, OptimizationPreset

ALGORITHM_CHOICES = [
    ('nsga2', 'NSGA-II'),
    ('nsga3', 'NSGA-III'),
]

VISCOUS_CHOICES = [
    ('flat_plate', 'Flat Plate Analojisi'),
    ('empirical', 'Ampirik Duzeltme'),
    ('none', 'Duzeltme Yok'),
]


class WizardConfigForm(forms.Form):
    """4-step wizard form — scenario + preset + overrides.

    Step 1: Select mission scenario (hidden, set by JS)
    Step 2: Select optimization preset (hidden, set by JS)
    Step 3: Optionally override defaults (algorithm, population, modules, etc.)
    Step 4: Review and launch
    """

    # ── Step 1: Scenario selection ──
    scenario = forms.ModelChoiceField(
        queryset=MissionScenario.objects.filter(is_active=True),
        label='Gorev Senaryosu',
        widget=forms.HiddenInput(),
        error_messages={'required': 'Bir gorev senaryosu secmelisiniz.'},
    )

    # ── Step 2: Preset selection ──
    preset = forms.ModelChoiceField(
        queryset=OptimizationPreset.objects.filter(is_active=True),
        label='Optimizasyon Seviyesi',
        widget=forms.HiddenInput(),
        error_messages={'required': 'Bir optimizasyon seviyesi secmelisiniz.'},
    )

    # ── Step 3: Overrides (all optional) ──
    name = forms.CharField(
        max_length=200,
        label='Calisma Adi',
        widget=forms.TextInput(attrs={
            'placeholder': 'ornek: UCAV_OPT_2026_v1',
            'class': 'form-input',
        }),
        error_messages={'required': 'Calisma adi zorunludur.'},
    )

    algorithm = forms.ChoiceField(
        choices=ALGORITHM_CHOICES,
        label='Algoritma',
        required=False,
        widget=forms.Select(attrs={'class': 'form-input'}),
    )

    population_size = forms.IntegerField(
        min_value=10,
        max_value=10000,
        required=False,
        label='Populasyon Boyutu',
        widget=forms.NumberInput(attrs={'class': 'form-input'}),
    )

    max_generations = forms.IntegerField(
        min_value=10,
        max_value=100000,
        required=False,
        label='Maksimum Nesil',
        widget=forms.NumberInput(attrs={'class': 'form-input'}),
    )

    n_workers = forms.IntegerField(
        min_value=0,
        max_value=128,
        required=False,
        label='Isci Sayisi (0 = otomatik)',
        widget=forms.NumberInput(attrs={'class': 'form-input'}),
    )

    seed = forms.IntegerField(
        min_value=0,
        max_value=999999,
        required=False,
        label='Rastgele Tohum',
        widget=forms.NumberInput(attrs={'class': 'form-input'}),
    )

    panel_count_wing = forms.IntegerField(
        min_value=10,
        max_value=200,
        required=False,
        label='Kanat Panel Sayisi',
        widget=forms.NumberInput(attrs={
            'type': 'range', 'min': '10', 'max': '200', 'step': '5',
            'class': 'form-range', 'id': 'panel_count_wing',
        }),
    )

    viscous_correction = forms.ChoiceField(
        choices=VISCOUS_CHOICES,
        required=False,
        label='Viskoz Duzeltme',
        widget=forms.Select(attrs={'class': 'form-input'}),
    )

    # ── Module override toggles ──
    mod_stealth = forms.BooleanField(required=False, label='Stealth (RCS)')
    mod_engine_cycle = forms.BooleanField(required=False, label='Motor Dongusu')
    mod_control = forms.BooleanField(required=False, label='Kontrol & Stabilite')
    mod_combat = forms.BooleanField(required=False, label='Muharebe')
    mod_mission = forms.BooleanField(required=False, label='Gorev Profili')
    mod_advanced_structures = forms.BooleanField(required=False, label='Gelismis Yapi')

    def clean_name(self):
        """Validate run name is descriptive and reasonable."""
        name = self.cleaned_data['name'].strip()
        if len(name) < 3:
            raise ValidationError('Calisma adi en az 3 karakter olmalidir.')
        return name

    def clean(self):
        """Cross-field validation for scenario/preset/override consistency."""
        cleaned = super().clean()
        scenario = cleaned.get('scenario')
        preset = cleaned.get('preset')
        pop = cleaned.get('population_size')
        gen = cleaned.get('max_generations')

        if not scenario or not preset:
            return cleaned

        # Warn if override drastically exceeds preset (> 4x evaluations)
        effective_pop = pop or preset.population_size
        effective_gen = gen or preset.max_generations
        total_evals = effective_pop * effective_gen
        preset_evals = preset.population_size * preset.max_generations

        if total_evals > preset_evals * 4:
            self.add_error(None, ValidationError(
                'Toplam degerlendirme sayisi (%(evals)s) secilen preset\'in '
                '4 katini asiyor (%(preset_evals)s). Parametre degerlerini kontrol edin.',
                params={'evals': f'{total_evals:,}', 'preset_evals': f'{preset_evals:,}'},
                code='eval_overflow',
            ))

        return cleaned
