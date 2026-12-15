from django.urls import path

from .views import RegisterView, TaskDetailView, TaskListCreateView


urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("tasks/", TaskListCreateView.as_view(), name="task-list-create"),
    path("tasks/<int:task_id>/", TaskDetailView.as_view(), name="task-detail"),
]
