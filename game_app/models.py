from django.db import models
from django.contrib.auth.models import User
import random
import uuid


# Create your models here.
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    profile_image = models.ImageField(upload_to='profiles/')

    # 🔥 NEW FIELD
    game_id = models.CharField(max_length=12, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.game_id:
            self.game_id = str(uuid.uuid4()).replace('-', '')[:10].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.user.username
    


class Score(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    easy_points = models.IntegerField(default=0)
    medium_points = models.IntegerField(default=0)
    hard_points = models.IntegerField(default=0)

    # 🔥 NEW FIELD (Win Streak)
    win_streak = models.IntegerField(default=0)

    def __str__(self):
        return self.user.username


class GameSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    level = models.CharField(max_length=10)

    target_number = models.IntegerField()
    attempts_left = models.IntegerField()

    is_won = models.BooleanField(default=False)

    # 🔥 NEW
    attempts_used = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.level}"
    

class GameHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    level = models.CharField(max_length=10)
    result = models.CharField(max_length=10)  # Win / Lose
    attempts_used = models.IntegerField()
    number = models.IntegerField()
    played_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.level} - {self.result}"