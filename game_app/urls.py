from django.urls import path
from . import views

urlpatterns = [
    path('', views.user_login, name="login"),
    path('register/', views.register, name="register"),
    path('logout/', views.user_logout, name="logout"),
    path('dashboard/', views.dashboard, name="dashboard"),
    path('start/<str:level>/', views.start_game, name="start_game"),
    path('play/<int:game_id>/', views.play_game, name="play_game"),
    path('leaderboard/<str:level>/', views.leaderboard, name='leaderboard'),
    path('leaderboard/<str:level>/data/', views.leaderboard_data, name='leaderboard_data'),
    path('global/', views.global_leaderboard, name='global'),
    path('global/data/', views.global_leaderboard_data, name="global_data"),
    path('profile/', views.profile, name="profile"),
    path('forgot/', views.forgot_gameid, name='forgot_gameid'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('dashboard-data/', views.dashboard_data, name='dashboard_data'),
    path('history/', views.history, name="history"),
    path('admin-panel/user/<int:user_id>/', views.admin_user_details, name='admin_user_details'),

    path('admin-panel', views.admin_dashboard, name="admin_dashboard"),
    path('admin-panel/users/', views.admin_users, name="admin_users"),
    path('admin-panel/games/', views.admin_games, name="admin_games"),
    path('admin-panel/history/', views.admin_history, name="admin_history"),
    path('admin-panel/data/', views.admin_dashboard_data, name="admin_dashboard_data"),
    path('admin-panel/users/data/', views.admin_users_data, name="admin_users_data"),
    path('admin-panel/games/data/', views.admin_games_data, name="admin_games_data"),
    path('admin-panel/history/data/', views.admin_history_data, name="admin_history_data"),
    path('admin-panel/user-history-data/<int:user_id>/', views.admin_user_history_data, name='admin_user_history_data'),
]