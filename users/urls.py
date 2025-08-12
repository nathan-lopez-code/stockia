from django.urls import path
from .views import login_user, logout_user, home, acces_denied, detail_user, delete_user, detail_user_gestionnaire

app_name = 'users'

urlpatterns = [
    path('login_user', login_user, name='login_user'),
    path('logout_user', logout_user, name='logout_user'),
    path('acces_refuse', acces_denied, name='acces_denied'),
    path('detail/<int:pk>/utilisateur', detail_user, name='detail_user'),
    path('supprimer/<int:pk>/utilisateur', delete_user, name='delete_user'),
    path('detail/<int:pk>/gestionnaire', detail_user_gestionnaire, name='detail_user_gestionnaire'),
    path('', home, name='home'),

]