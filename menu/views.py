from django.shortcuts import render

from .models import Food

def say_hello(request):
    queryset = Food.objects.all()

    return render(request, 'menu/hello.html', {'foods': list(queryset)})
