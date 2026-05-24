from django.db import models
from django.contrib.auth.models import User

# ── CATALOGUE (Reference data, created by admin) ──────────────────

class CatalogueModule(models.Model):
    intitule    = models.CharField(max_length=200, unique=True)
    coefficient = models.PositiveIntegerField()  # must sum to 60
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.intitule} (coeff: {self.coefficient})"


class CategorieEvaluation(models.Model):
    module = models.ForeignKey(
        CatalogueModule, on_delete=models.PROTECT,  # blocks deletion if used
        related_name='categories'
    )
    nom   = models.CharField(max_length=100)
    poids = models.FloatField()  # percentage, e.g. 40.0 for 40%

    def __str__(self):
        return f"{self.nom} ({self.poids}%) — {self.module.intitule}"


# ── USER DATA (Each student's choices) ───────────────────────────

class Profile(models.Model):
    ROLE_CHOICES = [('etudiant', 'Étudiant'), ('tuteur', 'Tuteur')]
    user   = models.OneToOneField(User, on_delete=models.CASCADE)
    role   = models.CharField(max_length=20, choices=ROLE_CHOICES)
    tuteur = models.ForeignKey(
        User, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='parraines'
    )

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class Inscription(models.Model):
    STATUT_CHOICES = [('ouverte', 'Ouverte'), ('verrouillee', 'Verrouillée')]
    etudiant        = models.ForeignKey(User, on_delete=models.CASCADE)
    annee_academique = models.CharField(max_length=20)  # e.g. "2025-2026"
    statut          = models.CharField(
        max_length=20, choices=STATUT_CHOICES, default='ouverte'
    )

    class Meta:
        unique_together = ('etudiant', 'annee_academique')

    def total_coefficients(self):
        return sum(
            mc.module_catalogue.coefficient
            for mc in self.modules_choisis.all()
        )

    def __str__(self):
        return f"{self.etudiant.username} — {self.annee_academique} [{self.statut}]"


class ModuleChoisi(models.Model):
    inscription      = models.ForeignKey(
        Inscription, on_delete=models.CASCADE, related_name='modules_choisis'
    )
    module_catalogue = models.ForeignKey(
        CatalogueModule, on_delete=models.PROTECT
    )

    class Meta:
        unique_together = ('inscription', 'module_catalogue')  # no duplicates

    def __str__(self):
        return f"{self.module_catalogue.intitule} → {self.inscription}"


class Note(models.Model):
    module_choisi = models.ForeignKey(
        ModuleChoisi, on_delete=models.CASCADE, related_name='notes'
    )
    categorie  = models.ForeignKey(CategorieEvaluation, on_delete=models.PROTECT)
    valeur     = models.FloatField()   # between 0 and 20
    date_saisie = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('module_choisi', 'categorie')  # one note per category

    def __str__(self):
        return f"{self.valeur}/20 — {self.categorie.nom}"