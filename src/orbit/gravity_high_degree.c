/* Fully normalized Cartesian solid harmonics, differentiated analytically.
 * The four complex components carry the harmonic and its x/y/z derivatives.
 * Cartesian coordinates are scaled by the EGM2008 reference radius.
 */
#include <complex.h>
#include <math.h>

#define MAX_DEGREE 90

void gravity_evaluate(int degree, int order, const double *c, const double *s,
                      const double *a, const double *b, const double *sector,
                      const double *q, double *out)
{
    const int stride = degree + 1;
    const double radius2 = q[0]*q[0] + q[1]*q[1] + q[2]*q[2];
    const double inv2 = 1.0/radius2;
    const double complex xy = q[0] + I*q[1];
    double w[MAX_DEGREE + 1];
    w[0] = sqrt(inv2);
    for (int n = 1; n <= degree; ++n)
        w[n] = w[n-1]*inv2;
    for (int j = 0; j < 4; ++j)
        out[j] = 0.0;

    double complex diagonal[4] = {1., 0., 0., 0.};
    for (int m = 0; m <= order; ++m) {
        if (m > 0) {
            for (int j = 1; j < 4; ++j) {
                const double complex dxy = j == 1 ? 1. : (j == 2 ? I : 0.);
                diagonal[j] = sector[m]*(xy*diagonal[j] + dxy*diagonal[0]);
            }
            diagonal[0] *= sector[m]*xy;
        }
        double complex current[4], previous[4] = {0., 0., 0., 0.};
        for (int j = 0; j < 4; ++j)
            current[j] = diagonal[j];

        for (int n = m; n <= degree; ++n) {
            const int k = n*stride + m;
            const double h = c[k]*creal(current[0]) + s[k]*cimag(current[0]);
            out[0] += w[n]*h;
            for (int j = 1; j < 4; ++j) {
                const double g = c[k]*creal(current[j]) + s[k]*cimag(current[j]);
                out[j] += w[n]*(g - (2*n+1)*h*q[j-1]*inv2);
            }
            if (n < degree) {
                const double an = a[k + stride], bn = b[k + stride];
                double complex next[4];
                next[0] = an*q[2]*current[0] - bn*radius2*previous[0];
                for (int j = 1; j < 4; ++j) {
                    next[j] = an*(q[2]*current[j] + (j == 3 ? current[0] : 0.))
                        - bn*(radius2*previous[j] + 2*q[j-1]*previous[0]);
                }
                for (int j = 0; j < 4; ++j) {
                    previous[j] = current[j];
                    current[j] = next[j];
                }
            }
        }
    }
}
