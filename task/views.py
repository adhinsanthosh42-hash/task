from django.shortcuts import get_object_or_404
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Task
from .serializers import RegisterSerializer, TaskSerializer


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=201)


class TaskListCreateView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tasks = Task.objects.filter(user=request.user).order_by("due_date", "id")
        status = request.query_params.get("status")
        if status:
            if status not in Task.Status.values:
                return Response(
                    {"status": [f"Invalid status. Choose from: {', '.join(Task.Status.values)}."]},
                    status=400,
                )
            tasks = tasks.filter(status=status)
        return Response(TaskSerializer(tasks, many=True).data)

    def post(self, request):
        serializer = TaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=201)


class TaskDetailView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_task(self, request, task_id):
        return get_object_or_404(Task, id=task_id, user=request.user)

    def get(self, request, task_id):
        task = self.get_task(request, task_id)
        return Response(TaskSerializer(task).data)

    def put(self, request, task_id):
        task = self.get_task(request, task_id)
        serializer = TaskSerializer(task, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request, task_id):
        task = self.get_task(request, task_id)
        serializer = TaskSerializer(task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, task_id):
        task = self.get_task(request, task_id)
        task.delete()
        return Response(status=204)
