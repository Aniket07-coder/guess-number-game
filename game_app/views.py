from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from .models import Profile, Score, GameHistory, GameSession 
import random
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.contrib.admin.views.decorators import staff_member_required
from .models import *


# Create your views here.

def register(req):
    if req.method == "POST":
        username = req.POST.get('username')
        password = req.POST.get('password')
        full_name = req.POST.get('full_name')
        email = req.POST.get('email')
        profile_image = req.FILES.get('profile_image')

        if User.objects.filter(username=username).exists():
            return render(req, 'user/register.html', {'error': 'Username exists'})
        
        if Profile.objects.filter(email=email).exists():
            return render(req, 'user/register.html', {'error': 'Email exists'})
        
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email
        )

        Profile.objects.create(
            user=user,
            full_name=full_name,
            email=email,
            profile_image=profile_image
        )

        Score.objects.create(user=user)

        return redirect('login')
    
    return render(req, 'user/register.html')



def user_login(req):

    error = ""

    if req.method == "POST":
        email = req.POST.get('email')
        password = req.POST.get('password')

        try:
            admin_user = User.objects.get(email=email)

            user = authenticate(
                username=admin_user.username,
                password=password
            )

            if user is not None:
                login(req, user)

                if user.is_superuser:
                    return redirect('admin_dashboard')
                
                return redirect('dashboard')
            
        except:
            pass

        try:
            profile = Profile.objects.get(email=email)

            user = authenticate(
                username=profile.user.username,
                password=password
            )

            if user is not None:

                login(req, user)

                return redirect('dashboard')
            
            else:
                error = "Wrong Password"
        except Profile.DoesNotExist:

            error = "Email not found"

    return render(req, 'user/login.html', {'error': error})


def user_logout(req):
    logout(req)
    return redirect('login')


@login_required
def dashboard(request):
    score = Score.objects.get(user=request.user)

    total = score.easy_points + score.medium_points + score.hard_points

    # rank calculate
    scores = list(Score.objects.all())
    scores.sort(key=lambda x: x.easy_points + x.medium_points + x.hard_points, reverse=True)

    user_rank = None
    for i, s in enumerate(scores, start=1):
        if s.user == request.user:
            user_rank = i
            break

    # next rank points
    next_points = 0
    if user_rank and user_rank > 1:
        above_user = scores[user_rank - 2]
        above_total = above_user.easy_points + above_user.medium_points + above_user.hard_points
        diff = above_total - total
        next_points = max(1, diff)

    return render(request, 'user/dashboard.html', {
        'score': score,
        'total': total,
        'user_rank': user_rank,
        'next_points': next_points
    })


@login_required
def start_game(request, level):
    ranges = {
        'easy': (0, 100, 7),
        'medium': (0, 500, 10),
        'hard': (0, 1000, 15)
    }

    low, high, attempts = ranges[level]

    game = GameSession.objects.create(
        user=request.user,
        level=level,
        target_number=random.randint(low, high),
        attempts_left=attempts
    )

    return redirect('play_game', game.id)


from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from .models import GameSession, GameHistory

@login_required
def play_game(request, game_id):
    game = get_object_or_404(GameSession, id=game_id, user=request.user)
    hint = ""

    total_attempts_map = {
        'easy': 7,
        'medium': 10,
        'hard': 15
    }

    if request.method == "POST":
        guess = int(request.POST['guess'])
        game.attempts_left -= 1

        # 🎉 WIN
        if guess == game.target_number:
            game.is_won = True
            game.save()

            update_score(request.user, game.level, True)

            total_attempts = total_attempts_map[game.level]

            # ✅ HISTORY SAVE
            GameHistory.objects.create(
                user=request.user,
                level=game.level,
                result="Win",
                attempts_used=total_attempts - game.attempts_left,
                number=game.target_number
            )

            return render(request, 'user/result.html', {
                'win': True,
                'level': game.level
            })

        # ❌ LOSE
        elif game.attempts_left == 0:
            game.save()

            update_score(request.user, game.level, False)

            total_attempts = total_attempts_map[game.level]

            # ✅ HISTORY SAVE
            GameHistory.objects.create(
                user=request.user,
                level=game.level,
                result="Lose",
                attempts_used=total_attempts,
                number=game.target_number
            )

            return render(request, 'user/result.html', {
                'lose': True,
                'level': game.level
            })

        else:
            hint = "Too High 🔽" if guess > game.target_number else "Too Low 🔼"

        game.save()

    return render(request, 'user/play.html', {'game': game, 'hint': hint})



def update_score(user, level, is_win):
    score, created = Score.objects.get_or_create(user=user) 

    points = {
        'easy': (3, -1),
        'medium': (5, -2),
        'hard': (7, -3)
    }

    win, lose = points[level]

    if level == 'easy':
        if is_win:
            score.easy_points += win
        else:
            score.easy_points = max(0, score.easy_points + lose)

    elif level == 'medium':
        if is_win:
            score.medium_points += win
        else:
            score.medium_points = max(0, score.medium_points + lose)

    else:
        if is_win:
            score.hard_points += win
        else:
            score.hard_points = max(0, score.hard_points + lose)

    score.save()




@login_required
def leaderboard(request, level):
    scores = list(Score.objects.select_related('user'))

    # 🔥 sort by level
    if level == 'easy':
        scores.sort(key=lambda x: x.easy_points, reverse=True)
    elif level == 'medium':
        scores.sort(key=lambda x: x.medium_points, reverse=True)
    else:
        scores.sort(key=lambda x: x.hard_points, reverse=True)

    # 👤 find user rank
    user_rank = None
    user_score = None

    for index, s in enumerate(scores, start=1):
        if s.user == request.user:
            user_rank = index
            user_score = s
            break

    # 🔁 pagination
    paginator = Paginator(scores, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # 👤 show only first page
    show_user_position = (page_number is None or page_number == '1')

    return render(request, 'user/leaderboard.html', {
        'page_obj': page_obj,
        'level': level,
        'user_rank': user_rank,
        'user_score': user_score,
        'show_user_position': show_user_position
    })


@login_required
def leaderboard_data(request, level):

    scores = list(Score.objects.select_related('user'))

    # sorting
    if level == 'easy':
        scores.sort(key=lambda x: x.easy_points, reverse=True)

    elif level == 'medium':
        scores.sort(key=lambda x: x.medium_points, reverse=True)

    else:
        scores.sort(key=lambda x: x.hard_points, reverse=True)

    # user rank
    user_rank = None
    user_score = None

    for index, s in enumerate(scores, start=1):

        if s.user == request.user:
            user_rank = index
            user_score = s
            break

    # pagination
    paginator = Paginator(scores, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # render leaderboard rows
    table_html = render_to_string(
        'user/leaderboard_table.html',
        {
            'page_obj': page_obj,
            'level': level,
            'request': request
        }
    )

    # render rank card
    rank_html = render_to_string(
        'user/leaderboard_rank_card.html',
        {
            'user_rank': user_rank,
            'user_score': user_score,
            'level': level,
            'request': request
        }
    )

    return JsonResponse({
        'table': table_html,
        'rank_card': rank_html
    })



@login_required
def global_leaderboard(request):
    scores = list(Score.objects.select_related('user'))

    # 🔥 sort by total
    scores.sort(
        key=lambda x: (x.easy_points + x.medium_points + x.hard_points),
        reverse=True
    )

    # 🔥 find user rank
    user_rank = None
    user_score = None

    for index, s in enumerate(scores, start=1):
        if s.user == request.user:
            user_rank = index
            user_score = s
            break

    # 🔁 pagination
    paginator = Paginator(scores, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # 👤 only first page pe show
    show_user_position = (page_number is None or page_number == '1')

    return render(request, 'user/global.html', {
        'page_obj': page_obj,
        'user_rank': user_rank,
        'user_score': user_score,
        'show_user_position': show_user_position
    })



from django.template.loader import render_to_string
from django.http import JsonResponse
from django.core.paginator import Paginator

@login_required
def global_leaderboard_data(request):

    scores = list(
        Score.objects.select_related('user')
    )

    scores.sort(
        key=lambda x: (
            x.easy_points +
            x.medium_points +
            x.hard_points
        ),
        reverse=True
    )

    user_rank = None
    user_score = None

    for index, s in enumerate(scores, start=1):

        if s.user == request.user:

            user_rank = index
            user_score = s

            break

    paginator = Paginator(scores, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    table_html = render_to_string(
        'user/global_table.html',
        {
            'page_obj': page_obj,
            'request': request
        }
    )

    rank_html = render_to_string(
        'user/global_rank_card.html',
        {
            'user_rank': user_rank,
            'user_score': user_score,
            'request': request
        }
    )

    return JsonResponse({

        'table': table_html,

        'rank_card': rank_html

    })



@login_required
def profile(request):
    profile = request.user.profile
    score = Score.objects.get(user=request.user)

    total = score.easy_points + score.medium_points + score.hard_points

    return render(request, 'user/profile.html', {
        'profile': profile,
        'score': score,
        'total': total
    })




def forgot_gameid(request):
    if request.method == "POST":
        game_id = request.POST.get('game_id')
        email = request.POST.get('email')

        try:
            profile = Profile.objects.get(game_id=game_id, email=email)
            user = profile.user

            # session me store kar
            request.session['reset_user_id'] = user.id

            return redirect('reset_password')

        except Profile.DoesNotExist:
            return render(request, 'user/forgot_gameid.html', {
                'error': 'Invalid Game ID or Email'
            })

    return render(request, 'user/forgot_gameid.html')



def reset_password(request):
    user_id = request.session.get('reset_user_id')

    if not user_id:
        return redirect('login')

    user = User.objects.get(id=user_id)

    if request.method == "POST":
        new_pass = request.POST.get('password')

        user.set_password(new_pass)
        user.save()

        # session clear
        del request.session['reset_user_id']

        return redirect('login')

    return render(request, 'user/reset_password.html')




@login_required
def dashboard_data(request):
    score = Score.objects.get(user=request.user)

    total = score.easy_points + score.medium_points + score.hard_points

    # 🔥 Ranking logic
    all_scores = Score.objects.all()
    sorted_scores = sorted(
        all_scores,
        key=lambda x: x.easy_points + x.medium_points + x.hard_points,
        reverse=True
    )

    rank = 1
    for s in sorted_scores:
        if s.user == request.user:
            break
        rank += 1

    # 🔥 next rank points calculation
    if rank == 1:
        next_points = 0
    else:
        next_user = sorted_scores[rank - 2]  # user above
        next_total = next_user.easy_points + next_user.medium_points + next_user.hard_points
        next_points = max(0, next_total - total)

    return JsonResponse({
        "easy": score.easy_points,
        "medium": score.medium_points,
        "hard": score.hard_points,
        "total": total,
        "rank": rank,
        "next_points": next_points   # ✅ IMPORTANT
    })



@login_required
def history(request):
    data = GameHistory.objects.filter(user=request.user).order_by('-played_at')

    paginator = Paginator(data, 10)

    page_number = request.GET.get('page')

    history = paginator.get_page(page_number)

    return render(request, 'user/history.html', {'history': history})




@staff_member_required
def admin_dashboard(request):

    total_users = User.objects.count()

    total_games = GameSession.objects.count()

    total_wins = GameHistory.objects.filter(
        result="Win"
    ).count()

    total_losses = GameHistory.objects.filter(
        result="Lose"
    ).count()

    total_matches = total_wins + total_losses
    
    if total_matches > 0:
        win_rate = round((total_wins / total_matches) *100)
    else:
        win_rate = 0


    top_scores = Score.objects.all()

    top_scores = sorted(
        top_scores,
        key=lambda x: (
            x.easy_points +
            x.medium_points +
            x.hard_points
        ),
        reverse=True
    )[:5]

    context = {

        'total_users': total_users,
        'total_games': total_games,
        'win_rate': win_rate,
        'total_wins': total_wins,
        'total_losses': total_losses,
        'top_scores': top_scores,

    }

    return render(
        request,
        'admin/dashboard.html',
        context
    )



@staff_member_required
def admin_dashboard_data(request):

    total_users = User.objects.count()

    total_games = GameSession.objects.count()

    total_wins = GameHistory.objects.filter(
        result="Win"
    ).count()

    total_losses = GameHistory.objects.filter(
        result="Lose"
    ).count()

    total_matches = total_wins + total_losses
    
    if total_matches > 0:
        win_rate = round((total_wins / total_matches) *100)
    else:
        win_rate = 0


    data = {

        'users': total_users,
        'games': total_games,
        'win_rate': win_rate,
        'wins': total_wins,
        'losses': total_losses,

    }

    return JsonResponse(data)


@staff_member_required
def admin_users(request):

    users = Profile.objects.select_related('user').order_by('-id')

    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    return render(request, 'admin/users.html', {
        'page_obj': page_obj
    })


@staff_member_required
def admin_users_data(request):

    users = Profile.objects.select_related('user').order_by('-id')

    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    table = render_to_string(
        'admin/users_table.html',
        {'page_obj': page_obj}
    )

    return JsonResponse({
        'table': table
    })


@staff_member_required
def admin_games(request):

    games = GameSession.objects.select_related('user').order_by('-id')

    paginator = Paginator(games, 10)
    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    return render(request, 'admin/games.html', {
        'page_obj': page_obj
    })


@staff_member_required
def admin_games_data(request):

    games = GameSession.objects.select_related('user').order_by('-id')

    paginator = Paginator(games, 10)
    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    table = render_to_string(
        'admin/games_table.html',
        {'page_obj': page_obj}
    )

    return JsonResponse({
        'table': table
    })


@staff_member_required
def admin_history(request):

    history = GameHistory.objects.select_related('user').order_by('-played_at')

    paginator = Paginator(history, 10)
    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    return render(request, 'admin/history.html', {
        'page_obj': page_obj
    })


@staff_member_required
def admin_history_data(request):

    history = GameHistory.objects.select_related('user').order_by('-played_at')

    paginator = Paginator(history, 10)
    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    table = render_to_string(
        'admin/history_table.html',
        {'page_obj': page_obj}
    )

    return JsonResponse({
        'table': table
    })


from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.template.loader import render_to_string

from .models import Profile, GameSession, GameHistory, Score


# 👤 USER DETAILS PAGE
@staff_member_required
def admin_user_details(request, user_id):

    profile = get_object_or_404(
        Profile,
        user__id=user_id
    )

    score = Score.objects.get(user=profile.user)

    histories = GameHistory.objects.filter(
        user=profile.user
    ).order_by('-played_at')

    paginator = Paginator(histories, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    total = (
        score.easy_points +
        score.medium_points +
        score.hard_points
    )

    return render(request, 'admin/user_details.html', {
        'profile': profile,
        'score': score,
        'page_obj': page_obj,
        'total': total
    })


# 🔄 AUTO UPDATE USER HISTORY
@staff_member_required
def admin_user_history_data(request, user_id):

    profile = get_object_or_404(Profile, user__id=user_id)

    histories = GameHistory.objects.filter(
        user=profile.user
    ).order_by('-played_at')

    paginator = Paginator(histories, 10)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    html = render_to_string(
        'admin/user_history_table.html',
        {
            'page_obj': page_obj
        }
    )

    return JsonResponse({
        'table': html
    })