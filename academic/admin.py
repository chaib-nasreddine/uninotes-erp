from django.contrib import admin
from .models import (CatalogueModule, CategorieEvaluation,
                     Profile, Inscription, ModuleChoisi, Note)

admin.site.register(CatalogueModule)
admin.site.register(CategorieEvaluation)
admin.site.register(Profile)
admin.site.register(Inscription)
admin.site.register(ModuleChoisi)
admin.site.register(Note)