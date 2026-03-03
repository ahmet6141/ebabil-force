"""Setup-env views — environment status and dependency checks."""

import sys

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .utils import check_package, check_python_version, detect_gpus, get_test_summary


REQUIRED_PACKAGES = [
    {'name': 'numpy', 'import_name': 'numpy', 'description': 'Sayisal hesaplama'},
    {'name': 'scipy', 'import_name': 'scipy', 'description': 'Bilimsel hesaplama'},
    {'name': 'pandas', 'import_name': 'pandas', 'description': 'Veri analizi'},
    {'name': 'matplotlib', 'import_name': 'matplotlib', 'description': 'Grafik cizimi'},
    {'name': 'pymoo', 'import_name': 'pymoo', 'description': 'Cok-amacli optimizasyon'},
    {'name': 'torch', 'import_name': 'torch', 'description': 'Derin ogrenme (PyTorch)'},
    {'name': 'cadquery', 'import_name': 'cadquery', 'description': '3D CAD modelleme'},
    {'name': 'pydantic', 'import_name': 'pydantic', 'description': 'Veri dogrulama'},
    {'name': 'pytest', 'import_name': 'pytest', 'description': 'Test altyapisi'},
    {'name': 'django', 'import_name': 'django', 'description': 'Web framework'},
    {'name': 'channels', 'import_name': 'channels', 'description': 'WebSocket destegi'},
    {'name': 'celery', 'import_name': 'celery', 'description': 'Gorev kuyrugu'},
    {'name': 'redis', 'import_name': 'redis', 'description': 'Redis istemcisi'},
    {'name': 'pyarrow', 'import_name': 'pyarrow', 'description': 'Parquet dosya destegi'},
    {'name': 'h5py', 'import_name': 'h5py', 'description': 'HDF5 dosya destegi'},
    {'name': 'markdown', 'import_name': 'markdown', 'description': 'Markdown isleme'},
]


def env_check(request):
    """Check Python version and installed packages."""
    python_info = check_python_version()

    packages = []
    installed_count = 0
    for pkg in REQUIRED_PACKAGES:
        result = check_package(pkg['import_name'])
        entry = {
            'name': pkg['name'],
            'description': pkg['description'],
            'installed': result['installed'],
            'version': result.get('version', ''),
        }
        packages.append(entry)
        if result['installed']:
            installed_count += 1

    total_count = len(REQUIRED_PACKAGES)

    context = {
        'python_info': python_info,
        'packages': packages,
        'installed_count': installed_count,
        'total_count': total_count,
        'all_ok': installed_count == total_count,
    }
    return render(request, 'setup_env/check.html', context)


def gpu_status(request):
    """Detect GPU availability and display status."""
    gpus = detect_gpus()
    context = {
        'gpus': gpus,
        'gpu_count': len(gpus),
    }
    return render(request, 'setup_env/gpu.html', context)


def test_status(request):
    """Show test results summary."""
    summary = get_test_summary()
    context = {
        'summary': summary,
    }
    return render(request, 'setup_env/tests.html', context)


@require_POST
def install_deps(request):
    """Endpoint for installing dependencies (returns JSON status)."""
    package_name = request.POST.get('package', '')
    if not package_name:
        return JsonResponse({'success': False, 'error': 'Paket adi belirtilmedi.'})

    allowed = [p['name'] for p in REQUIRED_PACKAGES]
    if package_name not in allowed:
        return JsonResponse({'success': False, 'error': f'"{package_name}" izin verilen paketler arasinda degil.'})

    return JsonResponse({
        'success': True,
        'message': (
            f'"{package_name}" kurulumu icin terminalde calistirin: '
            f'pip install {package_name}'
        ),
        'command': f'pip install {package_name}',
    })
