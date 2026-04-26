from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import MessageForm
from .models import Conversation, Message, Notification


def _check_access(user, conversation):
    return user.is_platform_admin or conversation.client_id == user.id or conversation.artisan_id == user.id


@login_required
def inbox(request):
    conversations = (
        Conversation.objects.select_related("client", "artisan", "service_request")
        .filter(Q(client=request.user) | Q(artisan=request.user))
        .order_by("-updated_at")
    )
    notifications = request.user.notifications.all()[:8]
    return render(
        request,
        "communications/inbox.html",
        {"conversations": conversations, "notifications": notifications},
    )


@login_required
def conversation_detail(request, pk):
    conversation = get_object_or_404(
        Conversation.objects.select_related("client", "artisan", "service_request"),
        pk=pk,
    )
    if not _check_access(request.user, conversation):
        raise Http404

    Message.objects.filter(conversation=conversation).exclude(sender=request.user).update(is_read=True)
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        message = form.save(commit=False)
        message.conversation = conversation
        message.sender = request.user
        message.save()
        recipient = conversation.artisan if request.user == conversation.client else conversation.client
        if recipient:
            Notification.objects.create(
                recipient=recipient,
                title="Nouveau message",
                body=message.content[:120],
                link=f"/messagerie/{conversation.pk}/",
                notification_type=Notification.Types.MESSAGE,
            )
        return redirect("communications:detail", pk=conversation.pk)

    messages = conversation.messages.select_related("sender")
    return render(
        request,
        "communications/conversation.html",
        {"conversation": conversation, "messages_list": messages, "form": form},
    )

# Create your views here.
