from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Profile, Inscription, CatalogueModule, ModuleChoisi, CategorieEvaluation, Note


def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        role = request.POST['role']
        user = User.objects.create_user(username=username, password=password)
        Profile.objects.create(user=user, role=role)
        login(request, user)
        return redirect('dashboard')
    return render(request, 'register.html')


def login_view(request):
    if request.method == 'POST':
        user = authenticate(
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, "Identifiants incorrects.")
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    profile = request.user.profile
    annee = "2025-2026"

    if profile.role == 'etudiant':
        inscription, _ = Inscription.objects.get_or_create(
            etudiant=request.user,
            annee_academique=annee
        )
        modules_choisis = inscription.modules_choisis.select_related('module_catalogue').all()

        modules_data = []
        for mc in modules_choisis:
            notes = mc.notes.select_related('categorie').all()
            moyenne = None
            if notes.exists():
                moyenne = sum(n.valeur * n.categorie.poids / 100 for n in notes)
            modules_data.append({'mc': mc, 'moyenne': moyenne})

        moyenne_generale = None
        modules_avec_moyenne = [m for m in modules_data if m['moyenne'] is not None]
        if modules_avec_moyenne:
            total_coeff = sum(m['mc'].module_catalogue.coefficient for m in modules_avec_moyenne)
            if total_coeff > 0:
                moyenne_generale = sum(
                    m['moyenne'] * m['mc'].module_catalogue.coefficient
                    for m in modules_avec_moyenne
                ) / total_coeff

        total_coeff = inscription.total_coefficients()
        points_restants = 60 - total_coeff

        return render(request, 'dashboard.html', {
            'inscription': inscription,
            'modules_data': modules_data,
            'moyenne_generale': moyenne_generale,
            'total_coeff': total_coeff,
            'points_restants': points_restants,
        })

    else:
        parraines = User.objects.filter(profile__tuteur=request.user)
        return render(request, 'dashboard_tuteur.html', {'parraines': parraines})


@login_required
def catalogue(request):
    modules = CatalogueModule.objects.prefetch_related('categories').all()
    inscription = Inscription.objects.filter(
        etudiant=request.user,
        annee_academique="2025-2026"
    ).first()
    deja_choisis = []
    total_coeff = 0
    points_restants = 60
    if inscription:
        deja_choisis = list(
            inscription.modules_choisis.values_list('module_catalogue_id', flat=True)
        )
        total_coeff = inscription.total_coefficients()
        points_restants = 60 - total_coeff
    return render(request, 'catalogue.html', {
        'modules': modules,
        'deja_choisis': deja_choisis,
        'total_coeff': total_coeff,
        'points_restants': points_restants,
    })


@login_required
def ajouter_module(request, module_id):
    module = get_object_or_404(CatalogueModule, id=module_id)
    inscription, _ = Inscription.objects.get_or_create(
        etudiant=request.user,
        annee_academique="2025-2026"
    )

    if inscription.statut == 'verrouillee':
        messages.error(request, "Votre inscription est verrouillée. Aucune modification n'est possible.")
        return redirect('catalogue')

    total_actuel = inscription.total_coefficients()
    nouveau_total = total_actuel + module.coefficient

    if nouveau_total > 60:
        messages.error(
            request,
            f"Impossible d'ajouter {module.intitule} (coefficient: {module.coefficient}). "
            f"Votre total actuel est {total_actuel}. "
            f"L'ajout porterait le total à {nouveau_total}, ce qui dépasse 60."
        )
        return redirect('catalogue')

    ModuleChoisi.objects.get_or_create(inscription=inscription, module_catalogue=module)

    if nouveau_total == 60:
        inscription.statut = 'verrouillee'
        inscription.save()
        messages.success(request, "Inscription verrouillée ! Vous pouvez maintenant saisir vos notes.")
    else:
        messages.success(request, f"Module ajouté. Total : {nouveau_total}/60 points.")

    return redirect('catalogue')


@login_required
def retirer_module(request, mc_id):
    mc = get_object_or_404(ModuleChoisi, id=mc_id, inscription__etudiant=request.user)
    if mc.inscription.statut == 'verrouillee':
        messages.error(request, "Votre inscription est verrouillée. Aucune modification n'est possible.")
        return redirect('dashboard')
    mc.delete()
    messages.success(request, "Module retiré.")
    return redirect('dashboard')


@login_required
def saisir_notes(request, mc_id):
    mc = get_object_or_404(ModuleChoisi, id=mc_id, inscription__etudiant=request.user)
    categories = mc.module_catalogue.categories.all()

    if request.method == 'POST':
        for cat in categories:
            valeur = request.POST.get(f'note_{cat.id}')
            if valeur:
                valeur = float(valeur)
                if 0 <= valeur <= 20:
                    Note.objects.update_or_create(
                        module_choisi=mc,
                        categorie=cat,
                        defaults={'valeur': valeur}
                    )
        messages.success(request, "Notes enregistrées !")
        return redirect('dashboard')

    notes_existantes = {n.categorie_id: n.valeur for n in mc.notes.all()}
    return render(request, 'saisir_notes.html', {
        'mc': mc,
        'categories': categories,
        'notes_existantes': notes_existantes,
    })