/*
 * Create with Intellij IDEA.
 * JDK Version :
 * @author : 162010125 张书康
 * Data : 2022/5/18
 * Time : 10:41 下午
 * Project name : faceidserver
 */
package com.ruoyi.web.controller.tool;


import lombok.extern.slf4j.Slf4j;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.Signature;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.annotation.Pointcut;
import org.aspectj.lang.reflect.MethodSignature;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.lang.reflect.Method;
import java.util.Objects;

@Slf4j
@Aspect
@Component
public class PermissionCheckAOP {

    @Pointcut("@annotation(PermissionCheck)")
    private void permissionCheckCut() {
    }

    @Value("${ruoyi.apiKey}")
    String apiKey;


    @Around("permissionCheckCut()")
    public Object around(ProceedingJoinPoint pjp) throws Throwable {
        Signature signature = pjp.getSignature();

        MethodSignature methodSignature = (MethodSignature) signature;
        Method targetMethod = methodSignature.getMethod();
        if (targetMethod.isAnnotationPresent(PermissionCheck.class)) {
            PermissionCheck permission = (PermissionCheck) targetMethod.getAnnotation(PermissionCheck.class);
            HttpServletRequest request = ((ServletRequestAttributes) Objects.requireNonNull(RequestContextHolder.getRequestAttributes())).getRequest();
            HttpServletResponse response = ((ServletRequestAttributes) Objects.requireNonNull(RequestContextHolder.getRequestAttributes())).getResponse();
            String parameterKey = request.getParameter("apiKey");
            if(!Objects.equals(parameterKey, apiKey)){
                throw new AccessDeniedException("权限码错误，请申请访问权限");
            }
            return pjp.proceed();
        }
        throw new AccessDeniedException("权限码错误，请申请访问权限");
    }
}
