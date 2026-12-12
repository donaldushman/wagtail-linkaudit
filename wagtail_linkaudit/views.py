from django.contrib import messages
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from .models import BrokenLink, WhitelistedURL

BROKEN_LINK_INDEX = "wagtailsnippets_wagtail_linkaudit_brokenlink:list"


def update_review_status(link, status, user):
    """Update a broken link's review status and attribution."""
    link.review_status = status
    link.reviewed_by = user
    link.reviewed_at = timezone.now()

    link.save(
        update_fields=[
            "review_status",
            "reviewed_by",
            "reviewed_at",
        ]
    )


@login_required
@permission_required(
    "wagtail_linkaudit.change_brokenlink",
    raise_exception=True,
)
@require_POST
@csrf_protect
def mark_as_reviewing(request, pk):
    """Mark a broken link as under review."""
    link = get_object_or_404(BrokenLink, pk=pk)

    update_review_status(link, "reviewing", request.user)

    messages.success(request, "Marked link as under review.")

    return redirect(BROKEN_LINK_INDEX)


@login_required
@permission_required(
    "wagtail_linkaudit.change_brokenlink",
    raise_exception=True,
)
@require_POST
@csrf_protect
def mark_as_fixed(request, pk):
    """Mark a broken link as fixed."""
    link = get_object_or_404(BrokenLink, pk=pk)

    update_review_status(link, "fixed", request.user)

    messages.success(request, "Marked link as fixed.")

    return redirect(BROKEN_LINK_INDEX)


@login_required
@permission_required(
    (
        "wagtail_linkaudit.change_brokenlink",
        "wagtail_linkaudit.add_whitelistedurl",
    ),
    raise_exception=True,
)
@require_POST
@csrf_protect
@transaction.atomic
def whitelist_url(request, pk):
    """Whitelist a URL and update its review status."""
    link = get_object_or_404(BrokenLink, pk=pk)

    _obj, created = WhitelistedURL.objects.get_or_create(
        url=link.target_url,
        defaults={
            "match_type": "exact",
            "reason": "Added from broken link review",
            "added_by": request.user,
        },
    )

    update_review_status(link, "whitelisted", request.user)

    if created:
        messages.success(
            request,
            f"Added {link.target_url} to the whitelist.",
        )
    else:
        messages.info(
            request,
            f"{link.target_url} is already whitelisted.",
        )

    return redirect(BROKEN_LINK_INDEX)
