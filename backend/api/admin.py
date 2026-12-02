from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models.user.user import UserProfile  # Adjust the import path if necessary
from .models.gym import Gym, GymMembership

class CustomUserAdmin(UserAdmin):
    model = UserProfile
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('bio', 'profile_picture')}),
    )

admin.site.register(UserProfile, CustomUserAdmin)


@admin.register(Gym)
class GymAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'invite_code', 'created_at')
    search_fields = ('name', 'owner__username')


@admin.register(GymMembership)
class GymMembershipAdmin(admin.ModelAdmin):
    list_display = ('gym', 'user', 'joined_at')
    search_fields = ('gym__name', 'user__username')
