package com.ruoyi.system.service.impl;

import java.util.List;
import com.ruoyi.common.utils.DateUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.ruoyi.system.mapper.AnaFormMapper;
import com.ruoyi.system.domain.AnaForm;
import com.ruoyi.system.service.IAnaFormService;

/**
 * 诊断单，字段待定Service业务层处理
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
@Service
public class AnaFormServiceImpl implements IAnaFormService 
{
    @Autowired
    private AnaFormMapper anaFormMapper;

    /**
     * 查询诊断单，字段待定
     * 
     * @param id 诊断单，字段待定主键
     * @return 诊断单，字段待定
     */
    @Override
    public AnaForm selectAnaFormById(Long id)
    {
        return anaFormMapper.selectAnaFormById(id);
    }

    /**
     * 查询诊断单，字段待定列表
     * 
     * @param anaForm 诊断单，字段待定
     * @return 诊断单，字段待定
     */
    @Override
    public List<AnaForm> selectAnaFormList(AnaForm anaForm)
    {
        return anaFormMapper.selectAnaFormList(anaForm);
    }

    /**
     * 新增诊断单，字段待定
     * 
     * @param anaForm 诊断单，字段待定
     * @return 结果
     */
    @Override
    public int insertAnaForm(AnaForm anaForm)
    {
        anaForm.setCreateTime(DateUtils.getNowDate());
        return anaFormMapper.insertAnaForm(anaForm);
    }

    /**
     * 修改诊断单，字段待定
     * 
     * @param anaForm 诊断单，字段待定
     * @return 结果
     */
    @Override
    public int updateAnaForm(AnaForm anaForm)
    {
        anaForm.setUpdateTime(DateUtils.getNowDate());
        return anaFormMapper.updateAnaForm(anaForm);
    }

    /**
     * 批量删除诊断单，字段待定
     * 
     * @param ids 需要删除的诊断单，字段待定主键
     * @return 结果
     */
    @Override
    public int deleteAnaFormByIds(Long[] ids)
    {
        return anaFormMapper.deleteAnaFormByIds(ids);
    }

    /**
     * 删除诊断单，字段待定信息
     * 
     * @param id 诊断单，字段待定主键
     * @return 结果
     */
    @Override
    public int deleteAnaFormById(Long id)
    {
        return anaFormMapper.deleteAnaFormById(id);
    }
}
