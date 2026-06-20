from django.contrib import admin

from .models import Material, MaterialCategory, StoreLocation, Unit, Vendor

admin.site.register(Unit)
admin.site.register(MaterialCategory)
admin.site.register(Material)
admin.site.register(StoreLocation)
admin.site.register(Vendor)
