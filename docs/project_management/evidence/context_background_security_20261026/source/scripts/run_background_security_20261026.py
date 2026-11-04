"""Isolated security compatibility rehearsal; no active service changes."""
import os
import scripts.review_context_security_20261026 as review

review.OUT = review.ROOT / os.environ.get('BACKGROUND_SECURITY_OUTPUT', '.tools/context-background-security-20261026')
review.PROJECT = os.environ.get('BACKGROUND_SECURITY_PROJECT', 'genomeflow-context-background-security-20261026')
review.FRONTEND_IMAGE = os.environ.get('BACKGROUND_FRONTEND_IMAGE', 'genomeflow-context-frontend:security-a11y-20261026')
original = review.compose

def checked(label, *args):
    result = original(label, *args)
    if label == 'fixtures':
        for name in ['check_context_local_security', 'check_context_security_boundaries_20261026']:
            original(name, 'run', '--rm', '--no-deps', '--entrypoint', 'python', 'runner', '/app/scripts/'+name+'.py')
    return result

review.compose = checked
if __name__ == '__main__':
    review.main()
